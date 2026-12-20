"""Matched 48 Hz interval motion and rigid instantaneous velocity during the stationary hold."""
import json
import numpy as np
from core.assembly import position_jacobian
from .embodiment_fixture_section_residual import TRACE_SHA,section_arm,CELL,ref

SOURCE="d0470e5fad5cb156e390d2418e471036ea46a71970eac692b06fd23590c08276"
MODES=("specified_support","sized_support")


def interval(left,right):
    if right["tick"]-left["tick"]!=4 or any(r["tick"]/192!=r["time_s"] for r in (left,right)):
        raise ValueError("Expected consecutive 48 Hz scores")
    def rate(a,b):
        return 48*np.subtract(b,a)
    rigid=rate(left["rigid_residual_base_m"],right["rigid_residual_base_m"])
    out=dict(start_s=left["time_s"],end_s=right["time_s"],rigid_interval_velocity_m_s=rigid.tolist(),
             rigid_interval_speed_m_s=float(np.linalg.norm(rigid)))
    for mode in MODES:
        correction=rate(left[mode]["structural_base_m"],right[mode]["structural_base_m"])
        combined=rigid+correction
        out[mode]=dict(structural_interval_velocity_m_s=correction.tolist(),structural_interval_speed_m_s=float(np.linalg.norm(correction)),
                       combined_interval_speed_m_s=float(np.linalg.norm(combined)),
                       signed_speed_change_m_s=float(np.linalg.norm(combined)-np.linalg.norm(rigid)))
    return out


def study():
    scores=ref.frozen("embodiment-fixture-section-residual-v1.json",SOURCE)
    trace=ref.frozen("embodiment-fixture-section-trace-v1.json",TRACE_SHA)
    if scores["source_sha256"]!=TRACE_SHA or scores["task_sha256"]!=trace["task_sha256"]:
        raise ValueError("Mismatched hold archives")
    arm=section_arm(ref.inputs(CELL[1],CELL[0])[0],trace["section_mm"])
    rows=scores["samples"][::4]
    if [r["tick"] for r in rows]!=list(range(384,768,4)):
        raise ValueError("Incomplete matched hold samples")
    samples=[]
    for l,r in zip(rows,rows[1:]):
        info=interval(l,r)
        for label,endpoint in (("start",l),("end",r)):
            state=trace["states"][endpoint["tick"]]
            v=position_jacobian(arm,np.array(state["q_rad"]))@state["velocity_rad_s"]
            info[label+"_rigid_instantaneous_speed_m_s"]=float(np.linalg.norm(v))
        samples.append(info)
    spec=ref.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    limit=spec["scoring"]["hold_speed_limit_m_s"]
    summary={}
    for m in MODES:
        peak=max(samples,key=lambda s:s[m]["structural_interval_speed_m_s"])
        changed=sum((s["rigid_interval_speed_m_s"]<=limit)!=(s[m]["combined_interval_speed_m_s"]<=limit) for s in samples)
        summary[m]=dict(peak_structural_interval_speed_m_s=peak[m]["structural_interval_speed_m_s"],
                        peak_start_s=peak["start_s"],peak_end_s=peak["end_s"],interval_threshold_flips=changed,
                        max_absolute_speed_change_m_s=max(abs(s[m]["signed_speed_change_m_s"]) for s in samples))
    return dict(schema="daedalus.fixture_section_rate.v1",source_sha256=SOURCE,trace_sha256=TRACE_SHA,
                interval_count=len(samples),diagnostic_threshold_m_s=limit,summary=summary,intervals=samples,
                scope="48 Hz base-frame displacement differences divided by elapsed time, on a stationary target. "
                      "Each norm is the magnitude of average vector velocity. Separate rigid instantaneous endpoint "
                      "speeds use the position Jacobian and joint velocity. No elastic instantaneous speed or dwell "
                      "score is inferred. The final interval ending at 4 s lacks a structural endpoint.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
