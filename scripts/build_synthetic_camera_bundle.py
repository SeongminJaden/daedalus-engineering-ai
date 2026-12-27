"""Build a synthetic COLMAP text camera bundle for local format validation."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

from scripts import audit_3dgs_editor_return as ply
from scripts import prepare_web_3dgs_fixture as fixture
from scripts import screen_3dgs_camera_calibration as camera


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode_zip(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return buf.getvalue()


def build():
    raw = fixture.encode()
    if digest(raw) != ply.SOURCE_SHA:
        raise ValueError("Changed synthetic source")
    fields = ply.parse_ply(raw)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
    rgb = np.rint(np.clip(.5 + .28209479177387814 * np.column_stack(
        [fields[f"f_dc_{i}"] for i in range(3)]), 0, 1) * 255).astype(int)
    rig = camera.RIG
    files = {"source/inspection-cell-v1.ply": raw}
    cameras = f"1 PINHOLE {rig['width']} {rig['height']} {rig['fx']} {rig['fy']} {rig['cx']} {rig['cy']}\n"
    images, tracks = [], [[] for _ in xyz]
    for image_id, view in enumerate(rig["cameras"], 1):
        eye, rot = camera.basis(view)
        q = Rotation.from_matrix(rot).as_quat()
        wxyz = [q[3], *q[:3]]
        translation = -rot @ eye
        pixels, image, _ = camera.render(raw, view, rig)
        if np.any(pixels < 0) or np.any(pixels[:, 0] >= rig["width"]) or np.any(pixels[:, 1] >= rig["height"]):
            raise ValueError("Source center outside synthetic image")
        name = f"view-{image_id}.png"
        png = io.BytesIO()
        Image.fromarray(np.rint(np.clip(image, 0, 1)*255).astype(np.uint8)).save(png, format="PNG")
        files["images/" + name] = png.getvalue()
        pose = " ".join(format(v, ".17g") for v in (*wxyz, *translation))
        images.append(f"{image_id} {pose} 1 {name}")
        images.append(" ".join(f"{u:.17g} {v:.17g} {i+1}" for i, (u, v) in enumerate(pixels)))
        for i in range(len(xyz)):
            tracks[i].extend((image_id, i))
    points = []
    for i, (position, color, track) in enumerate(zip(xyz, rgb, tracks, strict=True), 1):
        values = [str(i), *(format(v, ".17g") for v in position), *(str(v) for v in color), "0", *(str(v) for v in track)]
        points.append(" ".join(values))
    files.update({"sparse/0/cameras.txt": cameras.encode(),
                  "sparse/0/images.txt": ("\n".join(images) + "\n").encode(),
                  "sparse/0/points3D.txt": ("\n".join(points) + "\n").encode()})
    manifest = dict(schema="daedalus.synthetic_camera_bundle.v1", source_sha256=ply.SOURCE_SHA,
                    frame=rig["frame"], units="m", splats=len(xyz), views=len(rig["cameras"]),
                    files={name: digest(data) for name, data in files.items()},
                    scope="Synthetic pinhole images and exact center tracks. No capture or vendor compatibility verified.")
    files["manifest.json"] = json.dumps(manifest, sort_keys=True, indent=2).encode() + b"\n"
    return encode_zip(files)


def validate(bundle):
    with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)) or sum(i.file_size for i in archive.infolist()) > 64*1024*1024:
            raise ValueError("Invalid or oversized bundle")
        manifest = json.loads(archive.read("manifest.json"))
        if (manifest["schema"] != "daedalus.synthetic_camera_bundle.v1" or manifest["source_sha256"] != ply.SOURCE_SHA
                or set(names) != set(manifest["files"]) | {"manifest.json"}):
            raise ValueError("Invalid bundle manifest")
        files = {name: archive.read(name) for name in manifest["files"]}
    if any(digest(data) != manifest["files"][name] for name, data in files.items()):
        raise ValueError("Changed bundle file")
    raw = files["source/inspection-cell-v1.ply"]
    if digest(raw) != ply.SOURCE_SHA:
        raise ValueError("Changed source")
    fields = ply.parse_ply(raw)
    xyz = np.column_stack([fields[k] for k in ("x", "y", "z")])
    rows = files["sparse/0/images.txt"].decode().splitlines()
    if len(rows) != 2*manifest["views"] or len(xyz) != manifest["splats"]:
        raise ValueError("Invalid image or point count")
    rig = camera.RIG
    camera_fields = files["sparse/0/cameras.txt"].decode().split()
    if (camera_fields[:2] != ["1", "PINHOLE"] or len(camera_fields) != 8 or
            list(map(float, camera_fields[2:])) != [rig[k] for k in ("width", "height", "fx", "fy", "cx", "cy")]):
        raise ValueError("Changed camera intrinsics")
    points = files["sparse/0/points3D.txt"].decode().splitlines()
    if len(points) != len(xyz):
        raise ValueError("Changed sparse point count")
    for i, (line, position) in enumerate(zip(points, xyz, strict=True)):
        fields = line.split()
        if (len(fields) != 8 + 2*manifest["views"] or int(fields[0]) != i+1 or
                not np.allclose(list(map(float, fields[1:4])), position, rtol=0, atol=1e-12) or
                list(map(int, fields[8:])) != [v for image in range(1, manifest["views"]+1) for v in (image, i)]):
            raise ValueError("Changed sparse point tracks")
    max_error = 0.
    for image_id, (pose, observations) in enumerate(zip(rows[::2], rows[1::2], strict=True), 1):
        parts = pose.split()
        if (len(parts) != 10 or parts[0] != str(image_id) or parts[8] != "1" or
                parts[9] != f"view-{image_id}.png" or "images/" + parts[9] not in files):
            raise ValueError("Invalid image pose")
        with Image.open(io.BytesIO(files["images/" + parts[9]])) as image:
            if image.size != (rig["width"], rig["height"]) or image.format != "PNG":
                raise ValueError("Invalid image dimensions or format")
        w, x, y, z, tx, ty, tz = map(float, parts[1:8])
        rot = Rotation.from_quat([x, y, z, w]).as_matrix()
        local = xyz @ rot.T + [tx, ty, tz]
        if np.any(local[:, 2] <= 0):
            raise ValueError("Point behind camera")
        predicted = np.column_stack((rig["fx"]*local[:, 0]/local[:, 2]+rig["cx"],
                                     rig["fy"]*local[:, 1]/local[:, 2]+rig["cy"]))
        triples = np.asarray(observations.split(), float).reshape(-1, 3)
        if len(triples) != len(xyz) or not np.array_equal(triples[:, 2], np.arange(1, len(xyz)+1)):
            raise ValueError("Invalid point tracks")
        max_error = max(max_error, float(np.linalg.norm(predicted-triples[:, :2], axis=1).max()))
    if max_error > 1e-8 or not np.isfinite(max_error):
        raise ValueError("Camera reprojection mismatch")
    return dict(bundle_sha256=digest(bundle), source_sha256=ply.SOURCE_SHA, views=manifest["views"],
                points=len(xyz), max_reprojection_error_px=max_error, vendor_compatibility_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New ZIP file, never overwritten")
    args = parser.parse_args()
    data = build()
    report = validate(data)
    if args.output:
        with args.output.open("xb") as f:
            f.write(data)
    print(json.dumps(report, indent=2))
