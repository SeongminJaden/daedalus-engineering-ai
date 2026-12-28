"""Signed, constant shoulder assistance at fixed archived six-second loads."""
import json
import math

from . import embodiment_annular_sequence_duty as seq


SOURCE = ("embodiment-annular-gravity-v1.json",
          "310ca1cb085c00f6319677ca2972b2701eef5bda92ce342514bc33b7e7323ea9")
DUTY = ("embodiment-annular-sequence-duty-v1.json",
        "cffb6bad19090fab27d3094c64be3d7114d3a00cfd7d71dc014f35b2bb079d07")
UNCERTAINTY = .10


def intersect(intervals):
    if not intervals or any(x is None for x in intervals):
        return None
    lo, hi = max(x[0] for x in intervals), min(x[1] for x in intervals)
    return [lo, hi] if lo <= hi else None


def interval(torques, rms_cap, peak_cap, uncertainty):
    if (not torques or any(not math.isfinite(v) for v in torques)
            or any(not math.isfinite(v) or v < 0 for v in (rms_cap,peak_cap,uncertainty)) or uncertainty >= 1):
        raise ValueError("Invalid torque samples, caps or fractional uncertainty")
    mean = math.fsum(torques)/len(torques)
    variance = math.fsum((t-mean)**2 for t in torques)/len(torques)
    slack = rms_cap**2 - variance
    rms = [mean-math.sqrt(slack),mean+math.sqrt(slack)] if slack >= 0 else None
    peak = intersect([[max(torques)-peak_cap, min(torques)+peak_cap]])
    delivered = intersect([rms, peak])
    robust = (intersect([[a/s for a in delivered] for s in (1-uncertainty, 1+uncertainty)])
              if delivered is not None else None)
    return dict(mean_nm=mean,variance_nm2=variance,rms_interval_nm=rms,peak_interval_nm=peak,
                delivered_interval_nm=delivered, nominal_interval_nm=robust)


def witness(torques, nominal, rms_cap, peak_cap, uncertainty):
    endpoints = [nominal*(1-uncertainty),nominal*(1+uncertainty)]
    # Even an independently varying scale per interval is bounded at this specific setting.
    worst = [max(abs(t-a) for a in endpoints) for t in torques]
    rms, peak = math.sqrt(math.fsum(v*v for v in worst)/len(worst)), max(worst)
    return dict(delivery_endpoints_nm=endpoints, worst_rms_nm=rms,worst_peak_nm=peak,
                rms_margin_nm=rms_cap-rms,peak_margin_nm=peak_cap-peak,passes=rms<=rms_cap and peak<=peak_cap)


def report(root=seq.io.ROOT):
    refs=(SOURCE,DUTY,seq.SECOND,seq.ARC,seq.prior.RETURN)
    gravity,duty,new,ring,returned=[seq.io.read(root,*ref) for ref in refs]
    if any(gravity["sources"][k]!=h for k,h in refs[1:]):
        raise ValueError("Inconsistent gravity or sequence provenance")
    rms_cap = duty["limits_nm"][1]
    peak_cap = new["protocol"]["caps"]["requested_torque_nm"]
    loads,arms = {},{}
    for arm, second in new["cases"].items():
        first, ret = ring["cases"][arm], returned["cases"][arm]
        seq.chain(first,ret,second)
        runs = [s["run"] for s in first["segments"]]+[ret["run"]]+[s["run"] for s in second["segments"]]
        ids = [r["trace_sha256"] for r in runs]
        if ids!=gravity["cases"][arm]["trace_ids"] or ids!=duty["cases"][arm]["observed"]["trace_ids"]:
            raise ValueError("Wrong torque trajectory")
        commands=[row["command"] for run in runs for row in run["trace"][:-1]]
        if len(commands)!=192 or any(c["requested_nm"]!=c["applied_nm"] for c in commands):
            raise ValueError("Missing intervals or unequal requested and delivered demand")
        loads[arm]=[c["applied_nm"][1] for c in commands]
        arms[arm]=dict(trace_ids=ids,design=ret["design"],baseline=witness(loads[arm],0,rms_cap,peak_cap,0),
                       intervals=interval(loads[arm],rms_cap,peak_cap,UNCERTAINTY))
    joint=intersect([a["intervals"]["nominal_interval_nm"] for a in arms.values()])
    setting=None
    if joint:
        lower,upper=math.ceil(joint[0]*100),math.floor(joint[1]*100)
        if lower<=upper:
            setting=min(max(0,lower),upper)/100
    for arm, a in arms.items():
        a["selected_setting_witness"]=(witness(loads[arm],setting,rms_cap,peak_cap,UNCERTAINTY)
                                       if setting is not None else None)
    return dict(schema="daedalus.annular-assist.v1",sources=dict(refs),arms=arms,shoulder_axis=2,
                rms_cap_nm=rms_cap,peak_cap_nm=peak_cap,delivery_fraction_tolerance=UNCERTAINTY,
                shared_nominal_interval_nm=joint,minimum_magnitude_centinewton_meter_setting_nm=setting,
                scope="Motor torque equals archived signed demand minus delivered assistance. RMS uses all 192 "
                      "equal controller intervals. The nominal interval tolerates any fixed multiplicative delivery "
                      "factor from 0.90 to 1.10; the selected 0.01 N m increment is additionally checked against "
                      "interval-wise uncertainty. No added mass, altered dynamics, hardware fit, energy source, "
                      "thermal rating or assisted rollout is assessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
