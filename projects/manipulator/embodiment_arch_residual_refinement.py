"""Fixed 40 Hz feedback, with three midpoint plant grids on archived joint references."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from . import embodiment_arch_policy_residual as prior

SOURCE = ("embodiment-arch-policy-residual-v1.json",
          "6aeb0e4b6c91ce4d2253178b60d4038f433d84b870132896a3a14b2f2716b8d2")
RATES = (400,800,1600)
beam = prior.dyn.structure


def evaluate(job):
    case, dt = job
    path = case["path"]
    arm = prior.arms()[int(case["wall_mm"]==2)]
    if prior.bc._digest(path)!=case["path_sha256"] or prior.bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"]:
        raise ValueError("Changed design or adapted knots")
    rows = []
    for hz in RATES:
        run = prior.base.replay(arm,path,dt,hz,hold_acceleration=beam.slowing.shelf.position.position_acceleration)
        trace = beam.replay(arm,path,dt,run,beam.section(arm))
        old = case["run"]
        if [s["time_s"] for s in run["sites"]]!=[s["time_s"] for s in old["sites"]]:
            raise ValueError("Deadline changed")
        if not run["failure"] and [c["time_s"] for c in run["commands"]]!=prior.base.command_times(3*dt):
            raise ValueError("Controller clock changed")
        if hz==800:
            for a,b in zip(run["sites"],old["sites"],strict=True):
                if a["passes"]!=b["passes"] or abs(a["error_m"]-b["error_m"])>1e-12:
                    raise ValueError("Original deadline mismatch")
            for a,b in zip(run["commands"],old["commands"],strict=True):
                for key in ("requested_nm","applied_nm"):
                    np.testing.assert_allclose(a[key],b[key],rtol=0,atol=1e-10)
            for key,peak in trace["peaks"].items():
                np.testing.assert_allclose(peak[key],old["peaks"][key][key],rtol=1e-10)
        rows.append(dict(run=run,timestep_s=1/hz,peaks=trace["peaks"],sample_count=len(trace["samples"]),
                         trace_sha256=prior.bc._digest(trace),max_elbow_residual_nm=trace["max_elbow_residual_nm"]))
    return dict(wall_mm=case["wall_mm"],adapted=case["adapted"],design_sha256=case["design_sha256"],
                path_sha256=case["path_sha256"],source_run_sha256=prior.bc._digest(case["run"]),rates=rows)


def study():
    src = prior.base.retime.policy.segments.load(*SOURCE)
    if (prior.base.CONTROL_HZ,prior.base.fb.KP,prior.base.fb.KD)!=(40,36,12):
        raise ValueError("Changed controller")
    with ProcessPoolExecutor(max_workers=4) as pool:
        results=list(pool.map(evaluate,[(c,src["segment_s"]) for c in src["cases"]]))
    return dict(schema="daedalus.arch_residual_refinement.v1",source_sha256=SOURCE[1],
                **{k:src[k] for k in ("sources","fit_sha256","adapter_contract_sha256","checkpoint_sha256","checkpoint_file_sha256",
                     "seed_sha256","record_id","reference_sha256","task_id","origin_m","split","segment_s")},
                rates_hz=RATES,control_hz=40,gains=[36,12],cases=results,
                scope="One reused synthetic arch origin. Frozen reference knots and 40 Hz control law. "
                      "Command torque responds to each integration grid's state. Finite-grid comparison only.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,allow_nan=False))
