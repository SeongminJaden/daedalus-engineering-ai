"""Matched positive-sweep audit of spring-build-specific motor and beam margins."""
import json
import math

from . import embodiment_connector_loaded_commission
from . import embodiment_annular_direction_pair as directions
from . import embodiment_annular_opposite_high_repeat as high

w = high.w
HIGH = ("embodiment-annular-opposite-high-repeat-v1.json",
        "852b048b9def47ebbcb3460e33acc0bdaf0be0ee087e02b83df4f253a7141a22")


def margins(runs, plan, rms):
    maxima = {}
    def observe(key, value, witness):
        if not math.isfinite(value):
            raise ValueError("Nonfinite demand")
        if key not in maxima or value > maxima[key]["observed"]:
            maxima[key] = dict(observed=value, **witness)
    offset = 0
    for i, run in enumerate(runs):
        ticks = directions.repeat.commands(run)
        loc = dict(phase=directions.PHASES[i], knot=None if i==4 else i%5+1, trace_sha256=run["trace_sha256"])
        expected = {(j,"outgoing") for j in range(ticks)} | {(j+1,"incoming") for j in range(ticks)}
        if len(run["beam"])!=2*ticks or {(b["tick"],b["side"]) for b in run["beam"]}!=expected:
            raise ValueError("Incomplete beam sample roster")
        for key in ("stress_pa","displacement_m"):
            if run[key]!=max(b[key] for b in run["beam"]):
                raise ValueError("Incorrect recorded beam maximum")
            for b in run["beam"]:
                observe(key,b[key],dict(loc, tick=b["tick"], route_tick=offset+b["tick"],side=b["side"]))
        requested_max = 0.
        for t in run["trace"][:-1]:
            cmd=t["command"]
            if len(cmd["requested_nm"])!=6 or cmd["clipped_joints"]:
                raise ValueError("Unexpected motor command or clipping")
            for axis, torque in enumerate(cmd["requested_nm"]):
                requested_max=max(requested_max,abs(torque))
                observe("requested_nm",abs(torque),dict(loc, tick=t["tick"],route_tick=offset+t["tick"],
                                                       axis_index=axis,signed_nm=torque))
        if requested_max!=run["peak_requested_nm"] or run["clipped_commands"]!=0:
            raise ValueError("Incorrect recorded actuator maximum")
        offset+=ticks
    caps=plan["caps"]
    maxima["shoulder_rms_nm"]=dict(observed=rms[1],axis_index=1,command_count=offset)
    limits=dict(stress_pa=caps["stress_pa"],displacement_m=plan["limits"]["displacement_limit_m"],
                requested_nm=caps["requested_torque_nm"],shoulder_rms_nm=plan["shoulder_rms_cap_nm"])
    for key,witness in maxima.items():
        witness.update(limit=limits[key],margin=limits[key]-witness["observed"])
    return maxima


def paired_refs(a,b):
    if len(a)!=9 or len(b)!=9:
        raise ValueError("Missing movements")
    result=[]
    for x,y in zip(a,b,strict=True):
        if any(x[k]!=y[k] for k in ("phase","knot","commands","reference_sha256")):
            raise ValueError("Different timed reference")
        result.append(dict(phase=x["phase"],knot=x["knot"],reference_sha256=x["reference_sha256"],
                           low_trace_sha256=x["trace_sha256"],high_trace_sha256=y["trace_sha256"]))
    return result


def report(root=w.io.ROOT):
    low=directions.repeat
    refs=(directions.SOURCE,low.SOURCE,low.returning.SOURCE,low.returning.outward.SOURCE,
          HIGH,high.SOURCE,high.returning.SOURCE,low.returning.outward.first.ik.SOURCE)
    lr,lb,lo,lf,hr,hb,ho,reg=[w.io.read(root,*pin) for pin in refs]
    plan=reg["registration"]
    if (any(lr["sources"][n]!=h for n,h in (*refs[1:4],refs[-1]))
            or any(hr["sources"][n]!=h for n,h in (*refs[5:7],refs[-1]))
            or any(e["registration_sha256"]!=w.io.digest(plan) or e["status"]!="passed" for e in (lr,hr))
            or lb["nominal_spring"]!=hb["nominal_spring"] or lb["nominal_spring"]!=plan["nominal_spring"]):
        raise ValueError("Unmatched protocol or incomplete evidence")
    start=lf["start"]
    if start!=ho["segments"][0]["start"] or w.io.digest(start)!=plan["release_sha256"]:
        raise ValueError("Different station states")
    builds={}
    for name,doc,handoff,estimate in (
            ("low_preload",lr,low.return_handoff(lb,lo,lf),.304),
            ("high_preload",hr,high.return_handoff(hb,ho),.336)):
        state,prefix=handoff
        if (state!=doc["segments"][0]["start"] or doc["build_factors"]!=plan["builds"][name]
                or doc["sensor_estimate_nm"]!=estimate or any(doc[k]!=plan[k] for k in
                ("design","caps","limits","payload_kg","arc_cap_m","shoulder_rms_cap_nm"))):
            raise ValueError("Build or state mismatch")
        runs=prefix+[s["run"] for s in doc["segments"]]
        if [r["trace_sha256"] for r in runs]!=doc["trace_ids"]:
            raise ValueError("Unverified route traces")
        e=directions.audit(runs,start,doc["six_second_rms_nm"],doc["terminal"])
        e.update(margins=margins(runs,plan,e["six_second_rms_nm"]), factors=doc["build_factors"],reading_nm=estimate)
        builds[name]=e
    pair=paired_refs(*(builds[n]["movements"] for n in ("low_preload","high_preload")))
    limiting={k:min(builds,key=lambda n:builds[n]["margins"][k]["margin"]) for k in builds["low_preload"]["margins"]}
    return dict(schema="daedalus.annular-positive-build-pair.v1",sources=dict(refs),registration_sha256=w.io.digest(plan),
                design=plan["design"],nominal_spring=plan["nominal_spring"],payload_kg=plan["payload_kg"],
                start_sha256=plan["release_sha256"],builds=builds,paired_movements=pair,limiting_build=limiting,
                scope="Two simulated builds, each with its own registered calibration, on one positive sweep. "
                      "Peak requests use all six motor axes; beam demands use incoming and outgoing sampled loads. "
                      "Margins reference registered engineering limits. No continuous-time or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
