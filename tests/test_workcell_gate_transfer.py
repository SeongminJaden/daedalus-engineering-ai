import math

import numpy as np
import pytest
from scipy.spatial.transform import Rotation, Slerp

from scripts import prepare_workcell_gate_transfer as gate
from scripts.prepare_animated_slide import parse


def accessor(doc, binary, index):
    a = doc["accessors"][index]
    view = doc["bufferViews"][a["bufferView"]]
    width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4}[a["type"]]
    dtype = {5126: "<f4", 5125: "<u4"}[a["componentType"]]
    return np.frombuffer(binary, dtype=dtype, count=a["count"]*width,
                         offset=view.get("byteOffset", 0)+a.get("byteOffset", 0)).reshape(-1, width)


def test_preserves_workcell_and_encodes_declared_motion():
    original, original_data = parse((gate.ROOT / gate.SOURCE).read_bytes())
    for variant in gate.ANGLES:
        blob = gate.build(variant)
        doc, binary = parse(blob)
        assert binary.startswith(original_data)
        assert doc["nodes"][:len(original["nodes"])] == original["nodes"]
        assert doc["meshes"][:len(original["meshes"])] == original["meshes"]
        clip, = doc["animations"]
        gate_sampler, pallet_sampler = clip["samplers"]
        times = accessor(doc, binary, gate_sampler["input"])[:, 0]
        quats = accessor(doc, binary, gate_sampler["output"])
        rotation = Slerp(times, Rotation.from_quat(quats))([.53]).as_matrix()[0]
        angle = np.interp(.53, gate.TIMES, gate.ANGLES[variant])
        np.testing.assert_allclose(rotation, Rotation.from_rotvec([0, angle, 0]).as_matrix(), atol=2e-7)
        pt = accessor(doc, binary, pallet_sampler["input"])[:, 0]
        pos = accessor(doc, binary, pallet_sampler["output"])
        assert abs(np.interp(.53, pt, pos[:, 0])-np.interp(.53, gate.PALLET_TIMES, gate.PALLET_X)) < 2e-7
        assert [doc["nodes"][c["target"]["node"]]["name"] for c in clip["channels"]] == [
            "transfer-gate", "transfer-pallet"]
        assert gate.digest(blob) == gate.digest(gate.build(variant))


def test_separating_axis_controls():
    rows = gate.audit()["rows"]
    safe, late = rows
    assert safe["overlapping_samples"] == 0 and safe["minimum_axis_gap_mm"] > 90
    assert late["overlapping_samples"] > 0 and late["minimum_axis_gap_mm"] < -9
    # An unrotated gate spans the pallet lane at the pivot x coordinate.
    assert gate.separation(.45, "late") < gate.separation(.2, "late")
    with pytest.raises(ValueError):
        gate.separation(math.nan, "late")
    with pytest.raises(ValueError):
        gate.build("unknown")
