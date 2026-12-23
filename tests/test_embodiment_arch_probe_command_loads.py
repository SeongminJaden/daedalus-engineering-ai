import json
import numpy as np
from projects.manipulator import embodiment_arch_probe_command_loads as model


def test_byte_reproduction_and_equilibrium():
    d=model.study()
    fixed=model.fidelity.search.prior.frontier.prior.support.grid.fixed
    archive=fixed.bc.ROOT/"embodiment-arch-probe-command-loads-v1.json"
    assert archive.read_bytes()==(json.dumps(d,indent=2,allow_nan=False)+"\n").encode()
    assert len({(r["target_sha256"],r["design_sha256"]) for r in d["rows"]})==4
    for r in d["rows"]:
        base=r["states"]["original"]
        for k,s in r["states"].items():
            assert np.array_equal(np.subtract(s["gravity_hold_nm"],s["external_nm"]),s["required_hold_nm"])
            assert s["structural"]["peak_von_mises_pa"]>0
            if k!="original":
                assert s["goal_error_m"]<base["goal_error_m"]
                assert np.max(np.abs(np.subtract(s["required_hold_nm"],base["required_hold_nm"])))>0
                assert s["structural"]["tcp_displacement_m"]<base["structural"]["tcp_displacement_m"]
