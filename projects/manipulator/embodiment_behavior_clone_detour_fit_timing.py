"""Wall-clock latency of the archived first-interval fit, with inputs preloaded."""
import json
from statistics import median
from time import perf_counter_ns
import numpy as np
from . import embodiment_behavior_clone_detour_first_delay as delayed

SOURCE=("embodiment-behavior-clone-detour-first-delay-v1.json",
        "65775db7ee819cdd569e40dad7dbfe2ae6d10777ff1ff8ab4447c86a52fefabf")
PERIOD_HZ=48


def measure(compute, reference, clock=perf_counter_ns):
    if compute()!=reference:
        raise ValueError("Warmup did not reproduce the archived fit")
    durations=[]
    for _ in range(3):
        start=clock()
        result=compute()
        elapsed=clock()-start
        if elapsed<=0 or result!=reference:
            raise ValueError("Invalid timing or mismatched fit")
        durations.append(elapsed)
    typical=median(durations)
    return dict(clock="perf_counter_ns",warmups_excluded=1,elapsed_ns=durations,
                median_ms=typical/1e6,minimum_ms=min(durations)/1e6,maximum_ms=max(durations)/1e6,
                control_period_ms=1000/PERIOD_HZ,median_periods=typical*PERIOD_HZ/1e9,
                trials_within_one_period=sum(ns*PERIOD_HZ<=1_000_000_000 for ns in durations))


def prepare():
    model=delayed.immediate.estimator
    out=model.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    control=fb.dynamics.load(*SOURCE)
    source=delayed.immediate.SOURCE
    archive=fb.dynamics.load(*source)
    (row,)=[r for r in archive["rows"] if r["bin_rad"]==.0001]
    obs=row["observations"]
    if fb.bc._digest(obs)!=row["observations_sha256"] or control["receipt"]!=dict(observations_sha256=row["observations_sha256"],fit=row["fit"]):
        raise ValueError("Archived observations or simulation receipt mismatch")
    shapes=fb.dynamics.load(*out.plant.SOURCE)["candidates"]
    (geo,)=[g for g in shapes if fb.bc._digest(g["cases"]["nominal"])==archive["rigid_properties_sha256"]]
    props=geo["cases"]["nominal"]
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],geo["dimensions_mm"])
    q,v,tau,y=[np.array(obs[k]) for k in ("q0_rad","v0_rad_s","applied_nm","q1_rad")]
    def compute():
        return model.fit(lambda m:model.predict_pose(arm,props,q,v,tau,m),y)
    evidence=dict(fit_archive_sha256=source[1],delay_archive_sha256=SOURCE[1],
                  observations_sha256=row["observations_sha256"],rigid_properties_sha256=archive["rigid_properties_sha256"],
                  reproduced_fit=row["fit"])
    return compute,evidence


def study():
    compute,evidence=prepare()
    return dict(schema="daedalus.bc_detour_fit_timing.v1",deterministic_evidence=evidence,
                measured_timing=measure(compute,evidence["reproduced_fit"]),
                scope="One warmup followed by three sequential complete bounded fits; each fit starts with an empty "
                "candidate cache and recomputes physical predictions. Monotonic elapsed time excludes imports, file "
                "loading, model construction, receipt checks and serialization. Wall times are empirical and not part "
                "of any deterministic simulation digest. No worst-case timing guarantee, target hardware or control replay.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
