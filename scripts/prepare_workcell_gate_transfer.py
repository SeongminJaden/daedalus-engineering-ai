"""Add a synthetic hinged transfer gate beside the pinned high-detail workcell."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.prepare_animated_slide import parse, encode

SOURCE = "complex-workcell-002.glb"
PIVOT = (1.8, .35, -.14)
GATE_HALF = (.008, .08)  # Local X and Z.
PALLET_HALF = (.04, .04)
TIMES = (0., .2, .8, .98, 1.)
ANGLES = {"synchronized": (0., math.pi/2, math.pi/2, 0., 0.),
          "late": (0., 0., math.pi/2, 0., 0.)}
PALLET_TIMES = (0., .2, .8, 1.)
PALLET_X = (1.55, 1.55, 2.15, 2.15)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def build(variant):
    if variant not in ANGLES:
        raise ValueError("Unknown gate schedule")
    source = (ROOT / SOURCE).read_bytes()
    if digest(source) != PINS[SOURCE]:
        raise ValueError("Changed source")
    doc, binary = parse(source)
    if doc.get("animations") or len(doc["buffers"]) != 1:
        raise ValueError("Expected static single-buffer scene")
    data = bytearray(binary)

    def accessor(array, kind, component):
        array = np.ascontiguousarray(array)
        if len(data) % 4:
            data.extend(b"\0" * (-len(data) % 4))
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes))
        entry = dict(bufferView=view, componentType=component, count=len(array), type=kind,
                     min=np.atleast_1d(array.min(axis=0)).tolist(),
                     max=np.atleast_1d(array.max(axis=0)).tolist())
        doc["accessors"].append(entry)
        data.extend(array.tobytes())
        return len(doc["accessors"])-1

    def box(name, size, local_center, position):
        mesh = trimesh.creation.box(extents=size)
        vertices = (np.asarray(mesh.vertices) + local_center).astype("<f4")
        faces = np.asarray(mesh.faces, dtype="<u4").reshape(-1)
        pos = accessor(vertices, "VEC3", 5126)
        idx = accessor(faces, "SCALAR", 5125)
        doc["meshes"].append(dict(name=name, primitives=[dict(attributes=dict(POSITION=pos), indices=idx)]))
        node = dict(name=name, mesh=len(doc["meshes"])-1, translation=list(position))
        doc["nodes"].append(node)
        index = len(doc["nodes"])-1
        doc["scenes"][doc.get("scene", 0)]["nodes"].append(index)
        return index

    box("transfer-deck", (.8, .03, .24), (0, 0, 0), (1.85, .285, 0))
    box("transfer-pivot", (.025, .12, .025), (0, 0, 0), (1.8, .34, -.14))
    gate = box("transfer-gate", (.016, .08, .16), (0, 0, .08), PIVOT)
    pallet = box("transfer-pallet", (.08, .04, .08), (0, 0, 0), (PALLET_X[0], .32, 0))
    t_gate = accessor(np.array(TIMES, dtype="<f4"), "SCALAR", 5126)
    quats = np.array([[0, math.sin(a/2), 0, math.cos(a/2)] for a in ANGLES[variant]], dtype="<f4")
    q_gate = accessor(quats, "VEC4", 5126)
    t_pallet = accessor(np.array(PALLET_TIMES, dtype="<f4"), "SCALAR", 5126)
    p_pallet = accessor(np.array([[x, .32, 0] for x in PALLET_X], dtype="<f4"), "VEC3", 5126)
    doc["animations"] = [dict(name="transfer-gate", samplers=[
        dict(input=t_gate, output=q_gate, interpolation="LINEAR"),
        dict(input=t_pallet, output=p_pallet, interpolation="LINEAR")], channels=[
        dict(sampler=0, target=dict(node=gate, path="rotation")),
        dict(sampler=1, target=dict(node=pallet, path="translation"))])]
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, bytes(data))


def separation(time, variant):
    """Signed separating-axis gap for the gate and pallet in the horizontal plane."""
    if variant not in ANGLES or not math.isfinite(time) or not 0 <= time <= 1:
        raise ValueError("Invalid schedule or time")
    angle = float(np.interp(time, TIMES, ANGLES[variant]))
    c, s = math.cos(angle), math.sin(angle)
    rotation = np.array([[c, s], [-s, c]])
    center = np.array([PIVOT[0], PIVOT[2]]) + rotation @ np.array([0., .08])
    pallet = np.array([np.interp(time, PALLET_TIMES, PALLET_X), 0.])
    axes = [np.array([1., 0.]), np.array([0., 1.]), rotation[:, 0], rotation[:, 1]]
    gaps = [abs(float((pallet-center) @ axis))
            - float(np.abs(rotation.T @ axis) @ GATE_HALF)
            - float(np.abs(axis) @ PALLET_HALF) for axis in axes]
    return max(gaps)


def audit():
    rows = []
    for variant in ANGLES:
        blob = build(variant)
        samples = [(i/200, separation(i/200, variant)) for i in range(201)]
        worst = min(samples, key=lambda row: row[1])
        rows.append(dict(variant=variant, sha256=digest(blob), bytes=len(blob),
                         minimum_axis_gap_mm=worst[1]*1000, worst_time_s=worst[0],
                         overlapping_samples=sum(gap < 0 for _, gap in samples)))
    return dict(schema="daedalus.workcell_gate_transfer.v1", source=SOURCE, source_sha256=PINS[SOURCE],
                samples=201, rows=rows, scope="Synthetic gate and pallet horizontal separating-axis "
                "screen at 5 ms intervals. Vertical ranges overlap. No continuous collision, "
                "contact dynamics or service result is established.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, help="Write the selected GLB without overwriting")
    p.add_argument("--variant", choices=ANGLES, default="synchronized")
    args = p.parse_args()
    if args.output:
        with args.output.open("xb") as out:
            out.write(build(args.variant))
    else:
        print(json.dumps(audit(), indent=2, allow_nan=False))
