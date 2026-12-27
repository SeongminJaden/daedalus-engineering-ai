"""Append a synthetic label-roll fixture to the pinned high-detail workcell."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import SHA, SOURCE
from scripts.check_complex_workcell_bore_resolution import bore_radius
from scripts.audit_app_input_limits import inspect_glb
from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.estimate_app_input_payload import payload

CENTER = np.array([1.55, .0, -.20])  # glTF world coordinates, metres
SECTIONS = 256


def lathe(profile, sections=SECTIONS):
    mesh = trimesh.creation.revolve(np.asarray(profile), sections=sections)
    # Trimesh revolves about +Z; glTF uses +Y for the vertical axis.
    mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    mesh.apply_translation(CENTER)
    return mesh


def fixture():
    def box(size, center):
        m = trimesh.creation.box(extents=size)
        m.apply_translation(CENTER + center)
        return m
    shaft = trimesh.creation.cylinder(radius=.00998, height=.12, sections=SECTIONS)
    shaft.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    shaft.apply_translation(CENTER + [0, .88, 0])
    # Closed radial section includes a through bore and two spool flanges.
    profile = np.array([(10, 845), (57, 845), (60, 847), (60, 850),
                        (53, 851), (53, 879), (60, 880), (60, 883),
                        (57, 885), (10, 885), (10, 845)]) / 1000
    return {
        "label-roll-bench": box([.32, .04, .30], [0, .73, 0]),
        "label-roll-pedestal": box([.12, .07, .12], [0, .785, 0]),
        "label-roll-arbor": shaft,
        "label-roll-spool": lathe(profile),
        "label-roll-jaw-left": box([.018, .035, .065], [-.070, .865, 0]),
        "label-roll-jaw-right": box([.018, .035, .065], [.070, .865, 0]),
    }


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def build():
    source = SOURCE.read_bytes()
    if sha(source) != SHA:
        raise ValueError("Changed base workcell")
    doc, data = parse(source)
    if doc.get("animations") or len(doc["buffers"]) != 1:
        raise ValueError("Expected static single-buffer workcell")
    parts = fixture()
    if set(parts) & {n.get("name") for n in doc["nodes"]}:
        raise ValueError("Fixture node collision")
    material = len(doc["materials"])
    colors = [[.19, .24, .29, 1], [.31, .35, .39, 1], [.55, .60, .65, 1],
              [.13, .46, .72, 1], [.75, .43, .12, 1], [.75, .43, .12, 1]]
    for color in colors:
        doc["materials"].append(dict(pbrMetallicRoughness=dict(baseColorFactor=color, metallicFactor=.3,
                                                                roughnessFactor=.65)))
    def append(array, kind, component, target):
        nonlocal data
        a = np.ascontiguousarray(array)
        data += bytes(-len(data) % 4)
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=a.nbytes, target=target))
        index = len(doc["accessors"])
        record = dict(bufferView=view, componentType=component, count=len(a), type=kind)
        if kind == "VEC3":
            record.update(min=a.min(axis=0).tolist(), max=a.max(axis=0).tolist())
        doc["accessors"].append(record)
        data += a.tobytes()
        return index
    for i, (name, mesh) in enumerate(parts.items()):
        if not mesh.is_watertight or mesh.volume <= 0:
            raise ValueError("Fixture mesh must be closed and outward oriented: " + name)
        pos = append(mesh.vertices.astype("<f4"), "VEC3", 5126, 34962)
        idx = append(mesh.faces.astype("<u4").reshape(-1), "SCALAR", 5125, 34963)
        mesh_id = len(doc["meshes"])
        doc["meshes"].append(dict(name=name, primitives=[dict(attributes=dict(POSITION=pos), indices=idx,
                                                              material=material+i)]))
        node = len(doc["nodes"])
        doc["nodes"].append(dict(name=name, mesh=mesh_id))
        doc["scenes"][doc.get("scene", 0)]["nodes"].append(node)
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


def manifest(blob):
    parts = fixture()
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    def exported(name):
        transform, geometry = scene.graph[name]
        return scene.geometry[geometry].copy().apply_transform(transform)
    spool = exported("label-roll-spool")
    center = CENTER + [0, .865, 0]
    section = trimesh.intersections.mesh_plane(spool, [0, 1, 0], center)
    radius = bore_radius(section, center[[0, 2]])
    shaft = exported("label-roll-arbor")
    shaft_radius = np.linalg.norm(shaft.vertices[:, [0, 2]] - CENTER[[0, 2]], axis=1).max()
    doc, _ = parse(blob)
    history = web_sources()
    exact = sorted(job for job, digest in history.items() if digest == sha(blob))
    archived = archived_scene_matches(blob, history)
    if exact or archived["matching_jobs"]:
        raise ValueError("Previously submitted source")
    limits = inspect_glb(blob)
    limits["image_dimensions"] = [list(d) for d in limits["image_dimensions"]]
    return dict(schema="daedalus.workcell_label_roll.v1", source_sha256=SHA, output_sha256=sha(blob),
                bytes=len(blob), sections=SECTIONS, added_nodes=list(parts),
                added_triangles=sum(len(m.faces) for m in parts.values()),
                centered_bore_radius_mm=radius*1000, nominal_arbor_radius_mm=9.98,
                exported_arbor_radius_bound_mm=float(shaft_radius*1000),
                conservative_radial_clearance_um=float((radius-shaft_radius)*1e6),
                source_scene_nodes=len(doc["nodes"])-len(parts), frame="glTF Y-up metres",
                input_limits=limits, historical_jobs_checked=len(history), archived_scene_check=archived,
                hypothetical_app_payload=payload(doc, limits["image_dimensions"]),
                app_entitlement_verified=False, cloud_device_verified=False, cloud_cost_verified=False,
                live_job_list_verified=False, quote_credits=None, submission_authorized=False,
                scope="Synthetic static label-roll fixture beside the pinned workcell. Mid-plane radial "
                      "clearance is a conservative centered rigid-arbor screen, not full insertion or contact.")


def verify(directory):
    directory = Path(directory)
    expected = build()
    if ((directory / "workcell-label-roll.glb").read_bytes() != expected
            or json.loads((directory / "manifest.json").read_text()) != manifest(expected)):
        raise ValueError("Changed label-roll packet")
    return manifest(expected)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output-dir", type=Path)
    mode.add_argument("--verify-dir", type=Path)
    args = p.parse_args()
    if args.output_dir:
        blob = build()
        record = manifest(blob)
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / "workcell-label-roll.glb").write_bytes(blob)
        (args.output_dir / "manifest.json").write_text(json.dumps(record, indent=2, allow_nan=False)+"\n")
    print(json.dumps(verify(args.output_dir or args.verify_dir), indent=2, allow_nan=False))
