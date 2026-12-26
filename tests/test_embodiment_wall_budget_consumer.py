from copy import deepcopy
import hashlib
import json
import subprocess
import sys

import pytest

from projects.manipulator import embodiment_wall_budget_consumer as study


def test_registered_parity_and_objective_tradeoff():
    report=study.examples(study.load(study.DEFAULT_PATH))
    assert hashlib.sha256(study.dataset.prior.encoded(report).encode()).hexdigest()=="334aad6b423178f2cc9d8f31beeaa32a144f6f5c89351695877942616a25d532"
    choices={k:r["body"]["choice"] for k,r in report["scenarios"].items()}
    assert choices==dict(registered="4.1",relaxed_mass_first="4.0",relaxed_stress_first="4.1",tight_torque=None)
    r=report["scenarios"]["registered"]["body"]["scores"]["4.1"]
    assert r["margins"]["elapsed_s"]==0 and r["margins"]["stress_pa"]==pytest.approx(259.194919)
    assert r["witnesses"]=={"stress_pa":"mark_1","requested_nm":"mark_1"}


def test_caps_completeness_and_no_transfer_leakage():
    p=study.load(study.DEFAULT_PATH)
    for bad in (True,-1.,float("nan"),float("inf"),None,"95000"):
        with pytest.raises(ValueError,match="caps"):
            study.decide(p,dict(p["caps"],stress_pa=bad),"mass")
    with pytest.raises(ValueError,match="caps"):
        study.decide(p,{"mass_kg":1.33},"mass")
    with pytest.raises(ValueError,match="Objective"):
        study.decide(p,p["caps"],"weighted")
    altered=deepcopy(p)
    altered["role"]="evaluation_only_reused_fixture"
    with pytest.raises(ValueError,match="partition"):
        study.decide(altered,p["caps"],"mass")


def test_failed_and_missing_evidence_remain_distinct():
    p=study.load(study.DEFAULT_PATH)
    design=deepcopy(p["designs"]["4.1"])
    design["marks"].pop()
    score=study.score(design,2,p["caps"])
    assert score["status"]=="unknown" and score["metrics"]["elapsed_s"] is None
    assert score["observed_s"]==3. and "mark_2/missing" in score["missing"]
    design["marks"][0]["gates"]["stock"]=False
    rejected=study.score(design,2,p["caps"])
    assert rejected["status"]=="ineligible" and "mark_1/stock" in rejected["failures"]
    assert rejected["missing"]==score["missing"]


def test_user_scenario_cli():
    cmd=[sys.executable,"-m","projects.manipulator.embodiment_wall_budget_consumer","--objective","mass",
         "--stress-pa","97000","--mass-kg","1.33","--requested-nm","4","--elapsed-s","3.5"]
    result=subprocess.run(cmd,capture_output=True,text=True,check=True,timeout=10)
    assert json.loads(result.stdout)["body"]["choice"]=="4.0"
