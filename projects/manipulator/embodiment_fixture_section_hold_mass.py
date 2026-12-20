"""Diagnostic substitution of known simulated mass only at row-01 hold onset."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
from .embodiment_fixture_section_replication import SECTIONS, TASK, trial, ref

SOURCE="a246f0e8edc0186d0a64d848a014ccb8b5561b0051e82c91a598eef800d5ed31"


def replay(mass):
    digest=hashlib.sha256()
    count=0
    entry=None
    def capture(i,sub,q,v,a,tau):
        nonlocal count,entry
        if i<192:
            digest.update(json.dumps([i,sub,q.tolist(),v.tolist(),a.tolist(),tau.tolist()],
                                     separators=(",",":"),allow_nan=False).encode()+b"\n")
            count+=1
        elif i==192 and sub==0:
            entry=dict(q_rad=q.tolist(),velocity_rad_s=v.tolist())
    run=trial(SECTIONS[-1],task_id=TASK,predictor_uses_plant=True,torque_uses_plant=True,estimator_uses_plant=True,
              plant_sample=capture,hold_mass_override_kg=mass)
    return dict(run=run,prehold_samples=count,prehold_sha256=digest.hexdigest(),entry=entry,
                applied_hold_mass_kg=run["hold_fit"]["mass_kg"] if mass is None else mass)


def verify(before,after,old):
    if before["run"]!=old or before["prehold_samples"]!=384 or before["entry"] is None:
        raise ValueError("Control failed to reproduce archived trajectory outcome")
    if any(before[k]!=after[k] for k in ("prehold_sha256","entry","prehold_samples")) or any(
            before["run"][k]!=after["run"][k] for k in ("fit","hold_fit","at_2s","transfer_position_rms_m")):
        raise ValueError("Intervention changed pre-hold state or fitted evidence")


def study():
    source=ref.frozen("embodiment-fixture-section-replication-v1.json",SOURCE)
    with ProcessPoolExecutor(max_workers=2) as pool:
        before,after=pool.map(replay,(None,source["physical_payload_kg"]))
    verify(before,after,source["heavy_estimator"]["run"])
    return dict(schema="daedalus.fixture_section_hold_mass.v1",source_sha256=SOURCE,task_id=TASK,task_sha256=source["task_sha256"],
                reference=before,diagnostic_known_mass=after,identical_prehold=True,scope="Row-01 development candidate, "
                "zero-origin, matched heavy geometry. The known mass replaces the blend only at 2 s; the recorded "
                "hold fit remains the estimate. Diagnostic only, excluded from causal controller qualification.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
