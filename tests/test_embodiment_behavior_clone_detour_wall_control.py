import json
from pathlib import Path

from projects.manipulator import embodiment_behavior_clone_detour_wall_control as control


def test_fixed_mass_intervention_and_paired_ticks():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-wall-control-v1.json"
    archive = json.loads(path.read_text())
    previous = control.matrix.load(*control.SOURCE)
    nominal = control.matrix.load(*control.matrix.replay.wall.SOURCE)["deterministic_evidence"]["run"]
    fixed = archive["fixed_compensation_from_command_three_kg"]
    assert fixed == nominal["commands"][2]["controller_payload_kg"]
    assert archive["estimated_outcomes"] == previous["outcomes"]
    for case, estimated in (("thick", previous["thick"]), ("thin", control.matrix.load(*control.matrix.THIN))):
        run = archive["controls"][case]
        assert run["commands"][:2] == estimated["run"]["commands"][:2]
        assert [c["controller_payload_kg"] for c in run["commands"]] == [.25] * 2 + [fixed] * 23
        assert run["commands"][2]["controller_payload_kg"] != estimated["controller_mass_from_command_three_kg"]
        assert archive["paired_ticks"][case] == control.matrix.common_samples({"fixed":run,"estimated":estimated["run"]})
        assert archive["fixed_common_ticks"][23][case] == archive["paired_ticks"][case][23]["fixed"]
