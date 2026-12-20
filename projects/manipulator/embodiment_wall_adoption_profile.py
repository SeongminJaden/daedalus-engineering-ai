"""Two predefined near-three-update profiles on the matched 5.94 mm manufactured endpoint."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_intermediate_wall as pilot
from .embodiment_wall_mass import ref

CONTROL_SHA="fa2ba6e8dfb20a934af56e0613049a50b4176b14f3760f0518412518a8edf714"
PROFILES=((1/3,2/3,.95,1.),(1/3,2/3,.90,1.))
TRACKING_CAP=.00842


def run(fractions):
    return pilot.simulate(len(fractions),wall_mm=5.94,adoption_fractions=fractions)


def verdict(case,control):
    rms=case["rigid"]["transfer_rms_m"]
    complete=case["sample_count"]==768 and case["rigid"]["completed"]
    mass_ok=control["worst_manufactured_mass_kg"]<=control["forearm_mass_cap_kg"]
    tracking_ok=complete and rms is not None and rms<=TRACKING_CAP
    peak=case["common_support_peaks"].get("displacement_m")
    displacement_ok=complete and peak is not None and peak["displacement_m"]<=control["displacement_limit_m"]
    return dict(mass_pass=mass_ok,tracking_pass=tracking_ok,
                tracking_margin_m=TRACKING_CAP-rms if complete and rms is not None else None,
                sampled_displacement_pass=displacement_ok,rigid_and_support_pass=case["joint_pass"],
                all_pass=bool(mass_ok and tracking_ok and displacement_ok and case["joint_pass"]))


def study():
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",CONTROL_SHA)
    if (control["common_nominal_nm_rad"],control["required_margin_nm_rad"],control["task_sha256"],
        control["physical_section_mm"],control["indicated_mm"],control["velocity_phase"])!=(
            pilot.NOMINAL,pilot.FLOOR,pilot.TASK_SHA,[80,100,5.94],5.94,0.):
        raise ValueError("Changed lower-endpoint protocol")
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs=list(pool.map(run,PROFILES))
    originals=control["cases"]
    cases=[]
    for fractions,case in zip(PROFILES,runs,strict=True):
        comparable=case["prefix_count"]==98 and all(r["prefix_count"]==98 for r in originals)
        if comparable and any(case["prefix_sha256"]!=r["prefix_sha256"] or case["run"]["fit"]!=r["run"]["fit"] for r in originals):
            raise ValueError("Pre-adoption trajectory or causal mass estimate differs from frozen controls")
        cases.append(dict(fractions=fractions,matched_prefix_and_fit_verified=comparable,trial=case,
                          verdict=verdict(case,control)))
    return dict(schema="daedalus.wall_adoption_profile.v1",split="development",control_sha256=CONTROL_SHA,
                condition_id=control["condition_id"],task_sha256=control["task_sha256"],actual_wall_mm=5.94,
                indicated_wall_mm=5.94,velocity_phase=0.,mass_cap_kg=control["forearm_mass_cap_kg"],
                worst_manufactured_mass_kg=control["worst_manufactured_mass_kg"],
                nominal_nm_rad=pilot.NOMINAL,loss_fraction=.1,required_margin_nm_rad=pilot.FLOOR,
                displacement_limit_m=control["displacement_limit_m"],tracking_cap_m=TRACKING_CAP,
                archived_controls=[dict(updates=r["updates"],transfer_rms_m=r["rigid"]["transfer_rms_m"],
                                        effective_margin_nm_rad=r["support"]["effective_margin_nm_rad"],verdict=verdict(r,control)) for r in originals],
                cases=cases,scope="Two predefined cumulative profiles defer 5% or 10% of the fitted mass change "
                "to the fourth controller update. Both use the same delayed fit and preserve its value in the hold. "
                "One lower wall endpoint, matched reading, station 01 and zero phase; sampled rigid and one-way structural evidence.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
