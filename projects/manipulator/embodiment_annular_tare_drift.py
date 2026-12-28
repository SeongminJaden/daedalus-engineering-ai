"""Exact drift admissibility for two independently rounded tare and loaded readings."""
import json
from decimal import Decimal, ROUND_HALF_UP

from . import embodiment_stratified_episode_export as io


REPEAT=("embodiment-annular-tare-repeat-v1.json",
        "b21eb55896eacc8b887ddb98a0181d59887d26d91f4eb99b79e841e2998ff26c")
RESOLUTION=("embodiment-annular-tare-resolution-v1.json",
            "791cc585b2a0d15e8dc6d056e70ded31fe8b9bd12c5f00a60879bfb0cc72537b")
D=Decimal
STEP=D(".005")


def quantize(torque):
    return int((torque/STEP).to_integral_value(rounding=ROUND_HALF_UP))


def bin_edges(n):
    # Negative output owns its upper tie; positive output owns its lower tie.
    return ((D(n)-D(".5"))*STEP, n>0, (D(n)+D(".5"))*STEP, n<0)


def drift_interval(preload, tare_range, verified_counts):
    b0,b1=tare_range
    if (b0>b1 or not verified_counts or sorted(set(verified_counts))!=list(range(min(verified_counts),max(verified_counts)+1))):
        raise ValueError("Expected ordered tare range and consecutive verified counts")
    bounds=[]
    for n in range(quantize(b0),quantize(b1)+1):
        left,_,right,_=bin_edges(n)
        a,b=max(left,b0),min(right,b1)
        a_owned,b_owned=quantize(a)==n,quantize(b)==n
        low,low_owned,_,_=bin_edges(n+min(verified_counts))
        _,_,high,high_owned=bin_edges(n+max(verified_counts))
        # For every tare bias in this bin, the loaded reading must stay in the
        # contiguous union of allowed loaded bins. Extreme biases bind each side.
        bounds.append(dict(n=n,a=a,b=b,a_owned=a_owned,b_owned=b_owned,
                           low=low-preload-a,low_closed=low_owned or not a_owned,
                           high=high-preload-b,high_closed=high_owned or not b_owned))
    lower=max(v["low"] for v in bounds)
    upper=min(v["high"] for v in bounds)
    lc=all(v["low_closed"] for v in bounds if v["low"]==lower)
    hc=all(v["high_closed"] for v in bounds if v["high"]==upper)
    if lower>upper or (lower==upper and not(lc and hc)):
        return None,bounds
    return dict(lower=lower,lower_inclusive=lc,upper=upper,upper_inclusive=hc),bounds


def evidence_label(estimate,repeat,resolution):
    key=format(estimate,".3f")
    if key in repeat["cases"]:
        return "verified_six_seconds" if repeat["cases"][key]["status"]=="passed" else "observed_sequence_failure"
    if key in resolution["executions"]:
        return "two_knots_only" if resolution["executions"][key]["passed"] else "observed_two_knot_failure"
    return "unassessed"


def report(root=io.ROOT):
    repeat,res=[io.read(root,*ref) for ref in (REPEAT,RESOLUTION)]
    if (repeat["sources"][RESOLUTION[0]]!=RESOLUTION[1] or repeat["design"]!=res["design"] or
            repeat["build_factors"]!=res["build_factors"] or repeat["reference_sha256"][:2]!=res["reference_sha256"]):
        raise ValueError("Incompatible motion evidence")
    keys=repeat["estimates_nm"]
    if keys!=res["resolutions"]["0.005"]["estimates_nm"] or any(
            repeat["cases"][k]["status"]!="passed" or repeat["cases"][k]["six_second_rms_nm"] is None for k in keys):
        raise ValueError("Incomplete six-second evidence")
    counts=[int(D(k)/STEP) for k in keys]
    if any(D(k)!=STEP*n for k,n in zip(keys,counts)):
        raise ValueError("Nonintegral estimate count")
    p=D(res["preload_nm"])
    valid,bins=drift_interval(p,list(map(D,res["bias_range_nm"])),counts)
    if valid is None:
        raise ValueError("No common drift interval")
    eps=D(".000001")
    witnesses=[]
    for side,bias in (("lower",STEP/2),("upper",-STEP/2)):
        for delta in (valid[side]-eps,valid[side],valid[side]+eps):
            t=quantize(bias)
            loaded=quantize(p+bias+delta)
            estimate=STEP*(loaded-t)
            witnesses.append(dict(side=side,tare_bias_nm=bias,drift_nm=delta,loaded_bias_nm=bias+delta,
                                  tare_counts=t,loaded_counts=loaded,estimate_nm=estimate,
                                  evidence=evidence_label(estimate,repeat,res)))
    return dict(schema="daedalus.annular-tare-drift.v1",sources=dict([REPEAT,RESOLUTION]),preload_nm=p,
                resolution_nm=STEP,design=repeat["design"],tare_bias_range_nm=res["bias_range_nm"],
                drift_interval_nm=valid,per_tare_bin=bins,boundary_witnesses=witnesses,
                estimate_evidence={k:evidence_label(D(k),repeat,res) for k in sorted(set(res["executions"])|set(keys))},
                scope="Drift is loaded-reading bias minus tare-reading bias; tare bias can be anywhere in its "
                      "closed archived range. Loaded bias has no independent clipping constraint. Quantization is "
                      "nearest with signed half ties away from zero. Verified labels reuse both simulated six-second "
                      "controller inputs for one spring build and initial state. Outside the interval at least one "
                      "tare bias can produce an unverified input. No drift measurement or additional simulation.")


if __name__=="__main__":
    print(json.dumps(report(),default=str,sort_keys=True,indent=2,allow_nan=False))
