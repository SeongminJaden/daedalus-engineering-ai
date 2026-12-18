"""Compare two RK4 resolutions and archived held-torque replays at the same controller ticks."""
import hashlib
import json
import numpy as np

from .embodiment_path_replay import COM, PATH_SHA256, ROOT, qualified_designs, replay

PRIOR_SHA256 = "c34958eb405d07529178bab1fc002669081bf7e9260c143ffbdbaf6318b6c28b"


def compare(run, reference):
    trace, other = run["control_trace"], reference["control_trace"]
    distance = [np.linalg.norm(np.subtract(a["q_rad"], b["q_rad"]), ord=np.inf)
                for a,b in zip(trace, other) if a["end_s"] == b["end_s"]]
    return dict(common_sampled_ends=len(distance), max_joint_difference_rad=max(distance, default=None),
                tracking_rms_difference_m=(run["errors"]["tracking"]["rms_position_m"] -
                                           reference["errors"]["tracking"]["rms_position_m"])
                if run["elapsed_s"] == reference["elapsed_s"] else None)


def study():
    raw = (ROOT/"embodiment-substeps-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != PRIOR_SHA256:
        raise ValueError("Prior held-torque archive digest mismatch")
    prior = json.loads(raw)
    cases = []
    for role, choice, arm, design in qualified_designs():
        previous = next(c for c in prior["cases"] if c["role"] == role and c["design_sha256"] == choice["design_sha256"])
        rk = [replay(arm,design,8,10.,plant_substeps=n,integrator="rk4") for n in (1,2)]
        contrasts = [dict(method="rk4", substeps=1, **compare(rk[0],rk[1]))]
        for run in previous["runs"]:
            if run["limits_nm"] == rk[1]["limits_nm"]:
                contrasts.append(dict(method="constant_acceleration", substeps=run["plant_substeps_per_update"],
                                      **compare(run,rk[1])))
        for run in rk:
            del run["control_trace"]
        cases.append(dict(role=role,design_sha256=choice["design_sha256"],rk4_runs=rk,relative_to_rk4_two=contrasts))
    return dict(schema="daedalus.held_torque_convergence.v1", path_sha256=PATH_SHA256, prior_sha256=PRIOR_SHA256,
                control_hz=48, duration_s=2., limits_nm=[10.]*6,payload_kg=.5,payload_center_tool_m=COM,
                model="Rigid loaded plant, computed torque sampled at 48 Hz, clipped torque held at all RK4 stages.",
                scope="Numerical agreement at controller ticks over the modeled path.",cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
