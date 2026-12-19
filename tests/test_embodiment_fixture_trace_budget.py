import json

from projects.manipulator import embodiment_fixture_trace_budget as s


def test_independent_peaks_can_be_impossible_while_paired_loads_pass():
    rows=[dict(tick=i,forces_n=dict(zip(s.PLANES,forces))) for i,forces in enumerate(((3.,0.),(0.,-4.)))]
    d=s.compare(rows,1.,dict.fromkeys(s.PLANES,1.),4.5)
    assert d["paired"]["result"]["status"]=="finite" and d["paired"]["witness"]["tick"]==1
    assert d["componentwise"]["result"]["status"]=="infeasible"
    assert not d["componentwise"]["magnitudes_cooccur"]


def test_archived_governing_pair_matches_reconstructed_forces():
    d=json.loads((s.ROOT/"embodiment-fixture-trace-budget-v1.json").read_bytes())
    trace=s.frozen("embodiment-fixture-tracked-load-v1.json",s.CANDIDATE_SHA)
    spec=s.load_spec((s.ROOT/"embodiment-task-family-v1.json").read_bytes())
    arm=next(a for r,_,a in s.frozen_arms() if r==trace["role"])
    for period in d["periods"].values():
        site=period["paired"]["witness"]
        r=trace["states"][site["tick"]]
        args=[s.np.array(r[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2")]
        forces=s.loads(arm,*args,trace["physical_payload_kg"],spec["controller"]["known_payload_center_tool_m"])["distal_force_n"]
        assert list(site["forces_n"].values())==forces[1:]
        assert period["componentwise"]["result"]["minimum_common_stiffness_nm_rad"] >= period["paired"]["result"]["minimum_common_stiffness_nm_rad"]
