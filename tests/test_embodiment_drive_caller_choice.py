import hashlib
import itertools
import pytest

from projects.manipulator import embodiment_drive_caller_choice as study


def test_possible_completions_bound_observed_choice():
    receipt=study.audit()
    body=receipt["body"]
    assert receipt["sha256"]==study.boundary.dataset.digest(body)
    for name,row in body["decisions"].items():
        mass={k:r["required"]["mass_kg"] for k,r in body["requirements"].items()}
        costs=[]
        for bits in itertools.product((False,True),repeat=len(row["unassessed"])):
            possible=list(row["eligible"])+[k for k,b in zip(row["unassessed"],bits) if b]
            costs.append(min((mass[k] for k in possible),default=None))
        if row["chosen"]:
            assert row["optimal_mass_bounds_kg"]==[min(costs),max(costs)]
            assert row["chosen_mass_regret_bounds_kg"]==[0.,mass[row["chosen"]]-min(costs)]
        elif name=="unobserved_only":
            assert None in costs and any(x is not None for x in costs)
            assert row["decision"]=="abstain_incomplete"
        else:
            assert all(x is None for x in costs) and row["decision"]=="no_feasible_candidate"
    assert hashlib.sha256(study.boundary.dataset.io.prior.encoded(receipt).encode()).hexdigest()==(
        "f512bd12ef9d189b54da457b1e61dc7f459e79c19bd87f57b1c6708446b3eea5")


def test_custom_caps_and_unknown_ties():
    caps=dict(mass_kg=1.17,requested_torque_nm=3.8,stress_pa=99900.)
    r=study.audit({"local":caps})["body"]["decisions"]["local"]
    assert r["chosen"].endswith("ak80_64_kv80/adapted") and r["chosen_mass_regret_bounds_kg"]==[0.,0.]
    assert r["unassessed_equal_mass"]==[r["chosen"].replace("/adapted","/frozen")]
    for invalid in (True, float("nan"), -1., "4"):
        with pytest.raises(ValueError,match="numeric caps"):
            study.choose({},dict(caps,requested_torque_nm=invalid))
