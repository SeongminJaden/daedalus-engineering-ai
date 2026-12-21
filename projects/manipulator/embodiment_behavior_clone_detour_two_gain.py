"""Compare two fixed proportional gains from each two-command-fit first-hold arrival."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_two_rate as rate

SOURCE=rate.SOURCE
fb=rate.fb


def run(wall):
    cases=fb.dynamics.load(*SOURCE)["cases"][f"{wall}mm"]
    rows={}
    for key,base in cases.items():
        hold=rate.fit.known.hold.run(wall,arrival=base["motion"],plant_payload_kg=base["plant_payload_kg"],
             controller_payload_kg=base["fit"]["estimate_kg"],damping=13.2,proportional=39.6)
        if any(hold[k]!=base["hold"][k] for k in ("initial_state","carried_integral_rad_s2")):
            raise ValueError("Unmatched hold boundary")
        rows[key]=dict(hold=hold,controller_mass_kg=base["fit"]["estimate_kg"],outbound_sha256=fb.bc._digest(base["motion"]),
            baseline=rate.two.metrics(base),revised=rate.two.metrics(dict(base,hold=hold)))
    return rows


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_two_gain.v1",source_sha256=SOURCE[1],cases=cases,
        baseline_gain_s2=36.,revised_gain_s2=39.6,damping_s1=13.2,integral_gain_s3=48.,first_hold_deadline=72,
        scope="First-hold gain only; each paired arrival, fitted mass and integral comes from the identical "
              "192 Hz plant trajectory. Margins cover outbound and observed hold. Clearance sampled at 48 Hz. "
              "No destination, structural, hardware or continuous-time qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
