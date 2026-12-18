"""Reproject original texture data onto an unchanged synthetic height-field triangle soup."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts.surface_filter_388 import (ARCHIVE, bilinear, box_codes, factor, linear, score,
                                        textured_surface, uv_probes)


def reproject(mesh, pixels):
    result = mesh.copy()
    material = trimesh.visual.material.PBRMaterial(
        baseColorTexture=Image.fromarray(pixels), baseColorFactor=[.4, .4, .4, 1.])
    result.visual = trimesh.visual.texture.TextureVisuals(uv=result.vertices[:, :2], material=material)
    return result.export(file_type="glb")


def study(source, candidate, *, allow_candidate=False, save_64=None):
    ref = json.loads(ARCHIVE.read_bytes())
    if sha256(source).hexdigest() != ref["source"]["sha256"]:
        raise ValueError("Expected original job 388 surface")
    digest = sha256(candidate).hexdigest()
    archived = digest == ref["returned"]["sha256"]
    if not archived and not allow_candidate:
        raise ValueError("Unexpected returned mesh")
    factor(candidate)
    original, pixels = textured_surface(source)
    mesh, image = textured_surface(candidate)
    if not np.allclose(mesh.bounds[:, :2], [[0, 0], [1, 1]], atol=1e-5, rtol=0):
        raise ValueError("Expected one-metre XY square")
    base = np.asarray(list(uv_probes(original)))
    before = np.asarray(list(uv_probes(mesh)))
    if base.shape != (289, 5) or not np.array_equal(base[:, :2], before[:, :2]):
        raise ValueError("Unmatched probe grid")
    rgb = linear(pixels)
    reference = bilinear(rgb, base[:, 3:])[:, 2]
    labels = reference >= .5
    height_ok = np.abs(base[:, 2] - before[:, 2]) <= .0001
    cases = []
    for size in dict.fromkeys([(image.shape[1], image.shape[0]), (64, 64), (128, 128), (256, 256), (512, 512)]):
        blob = reproject(mesh, box_codes(rgb, size))
        restored, decoded = textured_surface(blob)
        if not np.array_equal(mesh.triangles, restored.triangles):
            raise ValueError("Triangle positions or ordering changed during export")
        sites = np.asarray(list(uv_probes(restored)))
        codes = linear(decoded)
        address = score(codes[:, :, :2], sites, factor(blob))
        blue = bilinear(codes, sites[:, 3:])[:, 2]
        correct = (blue >= .5) == labels
        if size == (64, 64):
            export_64 = blob
        cases.append(dict(size_px=list(size), glb_bytes=len(blob), sha256=sha256(blob).hexdigest(),
                          address=address, checker_correct=int(correct.sum()),
                          checker_and_height=int(sum(correct & height_ok)),
                          correct_with_margin_01=int(sum(correct & (abs(blue - .5) >= .1))),
                          mean_abs_blue_error=float(np.mean(abs(blue - reference)))))
    if save_64 is not None:
        with save_64.open("xb") as output:
            output.write(export_64)
    return dict(schema="daedalus.surface_reproject.v1", source_sha256=ref["source"]["sha256"],
                candidate_sha256=digest, matches_web_388=archived, input_bytes=len(candidate),
                triangles=len(mesh.faces), height_within_100um=int(height_ok.sum()),
                probes=len(labels), bright_source=int(labels.sum()), cases=cases,
                scope="Local planar reprojection and PNG export. Decoded triangle coordinates verified exactly.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("returned", type=Path)
    parser.add_argument("--candidate", action="store_true")
    parser.add_argument("--save-64", type=Path, help="Write the verified 64-square local control to a new GLB")
    args = parser.parse_args()
    print(json.dumps(study(args.source.read_bytes(), args.returned.read_bytes(),
                           allow_candidate=args.candidate, save_64=args.save_64), indent=2, allow_nan=False))
