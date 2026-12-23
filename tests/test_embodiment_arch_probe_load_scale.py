import json
import numpy as np
from projects.manipulator import embodiment_arch_probe_load_scale as model


def test_reproduction_and_fixed_pose_wrench_scaling(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("Unexpected refit or optimizer invocation")
    monkeypatch.setattr(model.optimizer,"optimize",forbidden)
    doc=model.study()
    path=model.optimizer.prior.frontier.prior.support.grid.fixed.bc.ROOT/"embodiment-arch-probe-load-scale-v1.json"
    assert path.read_bytes()==(json.dumps(doc,indent=2,allow_nan=False)+"\n").encode()
    assert [w["scale"] for w in doc["wrenches"]] == [.5,.75,1.,1.25,1.5]
    configurations=[s for r in doc["rows"] for c in r["designs"] for s in c["states"].values()]
    assert len(configurations)==72
    for s in configurations:
        assert set(s)=={"original","optimized","unconditional"}
        for state in s.values():
            assert state["within_limits"]
            ref=state["demands"][2]["displacement_base_m"]
            for trial in state["demands"]:
                assert np.allclose(trial["displacement_base_m"],np.array(ref)*trial["scale"],atol=1e-18,rtol=0)
                assert np.array_equal(trial["residual_m"],np.array(state["raw_residual_m"])+trial["displacement_base_m"])
