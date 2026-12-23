import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_arch_fallback_controller_transfer as transfer

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-fallback-controller-transfer-v1.json"


def test_replay_and_causal_model_assignment():
    result = transfer.study()
    assert ARCHIVE.read_bytes() == (json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
    cases = {(c["plant_wall_mm"], c["controller_wall_mm"]): c for c in result["cases"]}
    assert set(cases) == {(2,2),(2,4),(4,2),(4,4)}
    for (plant, controller), c in cases.items():
        run = c["feedback"]
        assert run["sites"][-1]["passes"] == (plant == controller)
        assert run["failure"] is None and run["clipped_commands"] == 0
        assert c["plant_sha256"] == cases[plant,plant]["controller_sha256"]
        assert c["controller_sha256"] == cases[controller,controller]["plant_sha256"]
        # Same initial observed state and controller must issue the identical first command.
        assert run["commands"][0] == cases[controller,controller]["feedback"]["commands"][0]
        if plant != controller:
            assert run["commands"][1] != cases[controller,controller]["feedback"]["commands"][1]
            assert c["terminal_error_delta_vs_matched_m"] > 0


def test_wrong_reference_hash_rejected(monkeypatch):
    fixed = transfer.baseline.segment.support.grid.fixed
    load = fixed.load

    def stale(name, digest):
        record = load(name, digest)
        if name == transfer.SOURCE[0]:
            record["reference"]["rows"][1]["goal_m"][0] += .001
        return record

    monkeypatch.setattr(fixed, "load", stale)
    with pytest.raises(ValueError, match="Reference"):
        transfer.study()
