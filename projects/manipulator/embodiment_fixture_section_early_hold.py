"""Keep the first causal payload estimate throughout the hold at both development stations."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from .embodiment_fixture_section_tracking import ref,SECTIONS,trial
from .embodiment_fixture_section_replication import SOURCE as SECOND
from .embodiment_fixture_section_residual import TRACE_SHA

FIRST="6b18dda03b0018663bd4e1284d86538a0753624a16b7c273595d25ddaff17a0b"


def record(digest,values):
    digest.update(json.dumps(values,separators=(",",":"),allow_nan=False).encode()+b"\n")


def replay(task):
    digest=hashlib.sha256()
    def capture(i,sub,q,v,a,tau):
        if i<192:
            record(digest,[i,sub,q.tolist(),v.tolist(),a.tolist(),tau.tolist()])
    run=trial(SECTIONS[-1],predictor_uses_plant=True,torque_uses_plant=True,estimator_uses_plant=True,
              retain_early_mass=True,plant_sample=capture,task_id=task)
    return run,digest.hexdigest()


def verify(run,control,actual,expected):
    if actual!=expected or any(run[k]!=control[k] for k in ("fit","at_2s","transfer_position_rms_m","transfer_orientation_rms_rad")):
        raise ValueError("Transfer states or fitted evidence differ from the matched blend")
    if run["hold_fit"]["mass_kg"]!=run["fit"]["mass_kg"] or "late_fit" in run["hold_fit"]:
        raise ValueError("Expected only the early estimate")


def study():
    first=ref.frozen("embodiment-fixture-section-hold-mass-v1.json",FIRST)["reference"]
    second=ref.frozen("embodiment-fixture-section-estimator-v1.json",SECOND)
    trace=ref.frozen("embodiment-fixture-section-trace-v1.json",TRACE_SHA)
    prefix=hashlib.sha256()
    for r in trace["states"][:384]:
        record(prefix,[*divmod(r["tick"],2),*[r[k] for k in ("q_rad","velocity_rad_s","acceleration_rad_s2","applied_nm")]])
    controls=[(first["run"],first["prehold_sha256"]),(second["run"],prefix.hexdigest())]
    tasks=("panel_rows-01","panel_rows-02")
    cases=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for task,(run,actual),(control,expected) in zip(tasks,pool.map(replay,tasks),controls,strict=True):
            verify(run,control,actual,expected)
            cases.append(dict(task_id=task,prehold_sha256=actual,matched_transfer=True,early_only=run,
                              blend={k:control[k] for k in ("criterion","hold_fit","at_4s","clip_counts")},
                              terminal_position_change_m=run["at_4s"]["position_norm_m"]-control["at_4s"]["position_norm_m"]
                              if run["at_4s"] and control["at_4s"] else None))
    return dict(schema="daedalus.fixture_section_early_hold.v1",split="development",cases=cases,
                sources=[FIRST,SECOND,TRACE_SHA],scope="Heavy geometry, candidate, zero velocity origin at both stations. "
                "Only the hold update rule changes. Shared pre-hold physical states and applied torques verified. "
                "The retained mass uses delayed observations through the first fit, with no physical mass input.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
