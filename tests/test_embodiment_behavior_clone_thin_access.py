import json
import pytest
from projects.manipulator import embodiment_behavior_clone_thin_access as m


def test_only_forearm_wall_changes():
    original=m.loaded.model.source.matched.inputs()[-2]
    catalog=m.fb.dynamics.load(m.GEOMETRY,m.GEOMETRY_SHA)["sections"]
    thin=m.geometry(original,catalog)
    assert thin.link("forearm").genome.section.wall_thickness_m==.002
    assert original.link("forearm").genome.section.wall_thickness_m==.003
    catalog["2"]["arm_sha256"]=catalog["3"]["arm_sha256"]
    with pytest.raises(ValueError,match="section design"):
        m.geometry(original,catalog)


def test_archived_state_and_comparator():
    archive=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-thin-access-v1.json").read_text())
    m.fb.bc.verify(archive)
    previous=m.fb.dynamics.load(m.bracket.continuation.SOURCE,archive["exact_control_sha256"])
    thin=m.geometry(m.loaded.model.source.matched.inputs()[-2],archive["sections"])
    row=archive["thin"]
    assert row["verification"]==m.tare.access.check_hold(thin,archive["goal_q_rad"],row)
    assert row["verification"]["eligible"] and row["loaded"]["release_state"]==row["last_state"]
    assert len(row["loaded"]["approach"]["trace"])==97
    assert archive["control_summary"]==previous["rows"]["matched_192"]["summary"]
    for phase in ("approach","hold"):
        trial=row["loaded"][phase]
        assert trial["clipped_updates"]==0 and trial["clearance"]["observed_sampled_pass"]
