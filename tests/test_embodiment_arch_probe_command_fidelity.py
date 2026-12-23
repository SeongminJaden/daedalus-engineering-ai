import json
import numpy as np
import pytest
from projects.manipulator import embodiment_arch_probe_command_fidelity as model


def test_archive_and_residual_identity():
    d=model.study()
    fixed=model.search.prior.frontier.prior.support.grid.fixed
    path=fixed.bc.ROOT/"embodiment-arch-probe-command-fidelity-v1.json"
    assert path.read_bytes()==(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    assert len({(r["target_sha256"],r["design_sha256"]) for r in d["rows"]})==4
    for r in d["rows"]:
        for state in r["states"].values():
            assert np.allclose(np.subtract(state["loaded_minus_goal_m"],state["loaded_minus_command_m"]),
                               r["command_minus_goal_m"],atol=1e-18,rtol=0)
        assert r["states"]["nominal_opt"]["goal_error_m"] < r["states"]["nominal_opt"]["command_error_m"]


def test_bad_command_coordinates_are_rejected():
    fixed=model.search.prior.frontier.prior.support.grid.fixed
    src=fixed.load(*model.search.prior.frontier.prior.SOURCE)
    s=next(s for c in src["cases"] for s in c["sites"] or [] if s["status"]=="evaluated")
    s["response"]["command_target_xyz_m"][0]+=.001
    with pytest.raises(ValueError,match="observed TCP plus action"):
        model.command(s,fixed.bc._digest,fixed.bc._digest(src["policy"]))
