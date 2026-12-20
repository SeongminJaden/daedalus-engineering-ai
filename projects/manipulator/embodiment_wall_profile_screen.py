"""Screen first-update advance and third-update deferral, then replay two nominated profiles."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import json

from . import embodiment_wall_adoption_profile as prior

PROFILE_SHA="eb73c59dfc309f39b05f6e7471ce132cb5f0576c060bcffb826a57bb2109e372"
ADVANCES=(.01,.02,.03,.04,.05)
DEFERRALS=(.04,.05,.06)


def screen(control,profiles):
    base,= (r for r in control["cases"] if r["updates"]==3)
    measured=[(0.,base)]+[(round(1-c["fractions"][2],2),c["trial"]) for c in profiles["cases"]]
    if [x for x,_ in measured]!=[0.,.05,.10]:
        raise ValueError("Unexpected measured deferral controls")
    def interpolate(x,get):
        (x0,r0),(x1,r1)=measured[:2] if x<=.05 else measured[1:]
        return get(r0)+(get(r1)-get(r0))*(x-x0)/(x1-x0)
    rows=[]
    for advance,defer in product(ADVANCES,DEFERRALS):
        # Area under unmatched mass fraction, measured in controller updates.
        net=defer-advance
        if net<0:
            continue
        tracking=prior.TRACKING_CAP-interpolate(net,lambda r:r["rigid"]["transfer_rms_m"])
        reserve=interpolate(defer,lambda r:r["support"]["effective_margin_nm_rad"])-prior.pilot.FLOOR
        rows.append(dict(advance=advance,deferral=defer,fractions=[1/3+advance,2/3,1-defer,1.],
                         predicted_tracking_margin_m=tracking,predicted_reserve_surplus_nm_rad=reserve))
    # Verify the smallest first change at each of the two smallest distinct tail deferrals
    # having positive buffer against both caps. Buffers select trials, not acceptance criteria.
    picks=[]
    for defer in DEFERRALS:
        possible=[r for r in rows if r["deferral"]==defer and r["predicted_tracking_margin_m"]>=1e-6
                  and r["predicted_reserve_surplus_nm_rad"]>=1000]
        if possible:
            picks.append(min(possible,key=lambda r:r["advance"]))
    if len(picks)<2:
        raise ValueError("Fewer than two screen candidates")
    return rows,picks[:2]


def study():
    control=prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json",prior.CONTROL_SHA)
    profiles=prior.ref.frozen("embodiment-wall-adoption-profile-v1.json",PROFILE_SHA)
    if profiles["control_sha256"]!=prior.CONTROL_SHA or profiles["tracking_cap_m"]!=prior.TRACKING_CAP:
        raise ValueError("Mismatched control archives")
    grid,picks=screen(control,profiles)
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(prior.run,[r["fractions"] for r in picks]))
    cases=[]
    for p,r in zip(picks,trials,strict=True):
        prefix=r["prefix_count"]==98
        if prefix and any(c["prefix_sha256"]!=r["prefix_sha256"] or c["run"]["fit"]!=r["run"]["fit"] for c in control["cases"]):
            raise ValueError("Pre-adoption trajectory or estimate differs from controls")
        v=prior.verdict(r,control)
        cases.append(dict(profile=p,trial=r,matched_prefix_and_fit_verified=prefix,verdict=v,
                          measured_reserve_surplus_nm_rad=(r["support"]["effective_margin_nm_rad"]-prior.pilot.FLOOR
                                                           if r["support"] else None)))
    return dict(schema="daedalus.wall_profile_screen.v1",split="development",sources=[prior.CONTROL_SHA,PROFILE_SHA],
                task_sha256=control["task_sha256"],condition_id=control["condition_id"],physical_section_mm=control["physical_section_mm"],
                indicated_mm=control["indicated_mm"],velocity_phase=control["velocity_phase"],
                mass_cap_kg=control["forearm_mass_cap_kg"],nominal_nm_rad=control["common_nominal_nm_rad"],
                required_margin_nm_rad=control["required_margin_nm_rad"],tracking_cap_m=prior.TRACKING_CAP,
                loss_fraction=.1,displacement_limit_m=control["displacement_limit_m"],screen=grid,cases=cases,
                assumptions="Linear interpolation of measured 0/5/10% tail-deferral controls. Tracking uses net deferred "
                "fraction after the first-step advance. Reserve uses third-step deferral alone, assuming the same peak "
                "continues to govern. Independent first-step sensitivities are unknown. Only simulated profiles are assessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
