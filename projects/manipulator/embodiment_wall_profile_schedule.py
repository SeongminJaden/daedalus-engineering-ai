"""Screen one bounded change to cumulative mass adoption at the original support rating."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_support as support

phase=support.phase
SUPPORT_SHA="72700bd2dfbd56545df47b499619fb5cd93ec63c4bb4b076a594a920f88df4a5"


def screen(matched,torque,half,tracking_cap,reserve):
    # A -> B changes cumulative fractions at updates 1 and 3 by +.01 and -.01.
    a,b=matched
    x,y=torque
    step=[v-u for u,v in zip(a["profile"]["fractions"],b["profile"]["fractions"],strict=True)]
    first=b["profile"]["fractions"]
    d_rms=b["trial"]["rigid"]["transfer_rms_m"]-a["trial"]["rigid"]["transfer_rms_m"]
    d_support=y["trial"]["support"]["effective_margin_nm_rad"]-x["trial"]["support"]["effective_margin_nm_rad"]
    rows=[]
    for n in range(1,6):
        fractions=[f+n*d for f,d in zip(first,step,strict=True)]
        rms=b["trial"]["rigid"]["transfer_rms_m"]+n*d_rms
        margin=half["support"]["effective_margin_nm_rad"]+n*d_support
        rows.append(dict(steps_from_B=n,fractions=fractions,estimated_matched_zero_tracking_margin_m=tracking_cap-rms,
                         estimated_torque_half_reserve_surplus_nm_rad=margin-reserve))
    candidates=[r for r in rows if r["estimated_matched_zero_tracking_margin_m"]>=1e-6
                and r["estimated_torque_half_reserve_surplus_nm_rad"]>=1000]
    return rows,next(iter(candidates),None)


def run(name,*,fractions):
    if name=="torque_only":
        return phase.replay(name,fractions=fractions)
    if name!="matched":
        raise ValueError("Unknown replay condition")
    return phase.bias.prior.pilot.simulate(len(fractions),wall_mm=5.94,adoption_fractions=fractions)


def study():
    ref=phase.bias.prior.ref
    resize=ref.frozen("embodiment-wall-profile-support-v1.json",SUPPORT_SHA)
    src=resize["source_sha256"]
    prior=ref.frozen("embodiment-wall-profile-assignment-phase-v1.json",src["phase"])
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",src["limits"])
    matched=ref.frozen("embodiment-wall-profile-screen-v1.json",src["matched"])["cases"]
    torque=ref.frozen("embodiment-wall-profile-torque-v1.json",src["torque_only"])["cases"]
    half=next(c["half_trial"] for c in prior["cases"] if c["assignment"]=="torque_only")
    if ([r["profile"]["fractions"] for r in matched]!=[r["fractions"] for r in torque] or
        matched[1]["profile"]["fractions"]!=prior["fractions"] or
        resize["result"]["governing_case"]!={"assignment":"torque_only","velocity_phase":.5}):
        raise ValueError("Changed calibration profiles or governing condition")
    rows,pick=screen(matched,torque,half,prior["tracking_cap_m"],prior["required_margin_nm_rad"])
    if pick is None:
        raise ValueError("No proposed schedule passes the development screen")
    names=("torque_only","matched")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(partial(run,fractions=pick["fractions"]),names))
    cases=[]
    for name,trial,old in zip(names,trials,(half,matched[1]["trial"]),strict=True):
        verified=trial["prefix_count"]==old["prefix_count"]==98
        if verified and (trial["prefix_sha256"]!=old["prefix_sha256"] or trial["run"]["fit"]!=old["run"]["fit"]):
            raise ValueError("Different trajectory or estimate before schedule change")
        cases.append(dict(assignment=name,velocity_phase=.5 if name=="torque_only" else 0.,
                          trial=trial,verified_prefix_and_fit=verified,
                          previous=phase.bias.prior.verdict(old,control),verdict=phase.bias.prior.verdict(trial,control)))
    return dict(schema="daedalus.wall_profile_schedule.v1",source_sha256={"support":SUPPORT_SHA,**src},
                split=prior["split"],task_id=prior["task_id"],task_sha256=prior["task_sha256"],actual_wall_mm=prior["actual_wall_mm"],
                nominal_nm_rad=prior["nominal_nm_rad"],loss_fraction=prior["loss_fraction"],
                required_margin_nm_rad=prior["required_margin_nm_rad"],tracking_cap_m=prior["tracking_cap_m"],
                mass_cap_kg=prior["mass_cap_kg"],displacement_limit_m=prior["displacement_limit_m"],model_walls_mm=prior["model_walls_mm"],
                screen=rows,selected=pick,cases=cases,both_replays_pass=all(r["verdict"]["all_pass"] for r in cases),
                scope="Linear extrapolation along the archived station 01 A-to-B profile change. Tracking slope from matched zero, "
                      "torque-only reserve slope from zero transferred to half bin. First schedule with estimated 1 µm tracking and "
                      "1,000 N·m/rad additional reserve buffers is nominated. Verdicts use original limits on two simulated cases.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
