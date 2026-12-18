"""Score raw checker labels and height at matched XY sites on a single textured surface."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.evaluate_app_surface import probe_hits
from scripts.paired_surface_388 import ARCHIVE


def textured_surface(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb")
    if len(scene.graph.nodes_geometry) != 1:
        raise ValueError("Expected one surface")
    mesh = scene.to_mesh()
    uv = getattr(mesh.visual, "uv", None)
    texture = getattr(getattr(mesh.visual, "material", None), "baseColorTexture", None)
    if uv is None or texture is None:
        raise ValueError("Missing UV or base colour texture")
    return mesh, np.asarray(texture.convert("RGB"))


def uv_probes(mesh):
    uv = mesh.visual.uv
    for x, y, hits in probe_hits(mesh):
        if len(hits) != 1:
            raise ValueError("Need one triangle at each probe")
        face, weights, height = hits[0]
        u, v = weights @ uv[mesh.faces[face]]
        if not (0 < u < 1 and 0 < v < 1):
            raise ValueError("Unsupported UV range")
        yield x, y, height, u, v


def texel_probes(blob):
    mesh, image = textured_surface(blob)
    for x, y, height, u, v in uv_probes(mesh):
        rgb = image[int((1-v)*image.shape[0]), int(u*image.shape[1])]
        yield x, y, height, rgb


def measure(blob):
    return np.asarray([(height*1000, rgb[2]) for _, _, height, rgb in texel_probes(blob)])


def score(source, candidate):
    if source.shape != (289, 2) or candidate.shape != source.shape or not np.isfinite([source, candidate]).all():
        raise ValueError("Incomplete grid")
    labels = source[:, 1] >= 128
    if set(source[:, 1]) != {0, 255}:
        raise ValueError("Expected binary source checker")
    blue = candidate[:, 1]
    bright, dark = blue[labels], blue[~labels]
    delta = bright[:, None] - dark
    correct = labels == (blue >= 128)
    gates = []
    for limit in (.05, .1, .2):
        within = np.abs(candidate[:, 0] - source[:, 0]) <= limit
        gates.append(dict(limit_mm=limit, height_pass=int(within.sum()), both_pass=int((within & correct).sum())))
    return dict(probes=len(source), bright_count=len(bright), dark_count=len(dark),
                mean_blue_bright=float(bright.mean()), mean_blue_dark=float(dark.mean()),
                auc=float(np.mean((delta > 0) + .5*(delta == 0))),
                true_bright=int(sum(bright >= 128)), true_dark=int(sum(dark < 128)), gates=gates)


def compare(source, candidate):
    record = json.loads(ARCHIVE.read_bytes())
    if sha256(source).hexdigest() != record["source"]["sha256"]:
        raise ValueError("Unexpected source")
    digest = sha256(candidate).hexdigest()
    return dict(schema="daedalus.surface_checker.v1", source_sha256=record["source"]["sha256"],
                candidate_sha256=digest, matches_web_388=digest == record["returned"]["sha256"],
                blue_threshold=128, **score(measure(source), measure(candidate)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("candidate")
    args = parser.parse_args()
    print(json.dumps(compare(Path(args.source).read_bytes(), Path(args.candidate).read_bytes()), indent=2))
