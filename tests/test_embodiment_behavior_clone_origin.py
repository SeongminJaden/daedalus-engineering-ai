import json
import numpy as np

from projects.manipulator import embodiment_behavior_clone_origin as m


def test_other_origin_is_translated_development_task():
    prev,a,b,pair=m.registered()
    assert a["split"]==b["split"]=="development"
    assert a["family"]==b["family"]=="diagonal_sweep"
    assert a["task_id"]!=b["task_id"]
    np.testing.assert_allclose(np.diff(a["xyz_m"],axis=0),np.diff(b["xyz_m"],axis=0),atol=1e-14)
    assert pair["design_sha256"]==prev["design_sha256"] and pair["forearm_change_m"]==0.
    assert pair["pair_id"]!=prev["pair_id"]


def test_origin_differences_and_interaction():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-origin-v1.json").read_text())
    m.fb.bc.verify(doc)
    for i,row in enumerate(doc["comparisons"]):
        for name in ("teacher","learned"):
            a,b=(row["endpoints_um"][arm][name] for arm in ("previous","other"))
            assert b==doc["runs"][name][i]["endpoint_goal_error_m"]*1e6
            assert b-a==row["other_minus_previous_um"][name]
        assert row["origin_policy_interaction_um"]==row["other_minus_previous_um"]["learned"]-row["other_minus_previous_um"]["teacher"]
    assert doc["endpoint_refinement"]==m.ref.compare([(row["plant_hz"],row["endpoints_um"]["other"])
                                                       for row in doc["comparisons"]])[0]
