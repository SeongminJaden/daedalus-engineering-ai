import json

import pytest

from scripts.check_workcell_parent import ROOT
from scripts.workcell_seam_translation import decode, fixture, merge, place, round_trip, study


def test_placement_preserves_local_data_but_world_precision_matters():
    report = study()
    assert report == json.loads((ROOT / "workcell-seam-translation-v1.json").read_bytes())
    reference = json.loads((ROOT / "workcell-seam-precision-v1.json").read_bytes())
    for row, baked in zip(report["results"], reference["results"][1:], strict=True):
        assert row["x_origin_m"] == baked["x_origin_m"]
        assert row["control_sha256"] != row["shifted_sha256"]
        assert row["max_pair_x_error_um"] < .031
        assert row["local_offsets_um"] == row["world_binary64_um"]
        assert all(abs(x-2) < .1 for x in row["local_offsets_um"])
        assert row["world_binary32_um"] == baked["recovered_offsets_um"]


def test_reject_wrong_origin_double_translation_and_geometry_change():
    _, source, _ = fixture()
    local = round_trip(merge(source), 0, 0)[0]
    placed = place(local, 64)
    with pytest.raises(ValueError, match="placement"):
        decode(placed, local, 4096)
    with pytest.raises(ValueError, match="untransformed"):
        place(placed, 64)
    edited = bytearray(placed)
    edited[-1] ^= 1
    with pytest.raises(ValueError, match="geometry"):
        decode(edited, local, 64)
