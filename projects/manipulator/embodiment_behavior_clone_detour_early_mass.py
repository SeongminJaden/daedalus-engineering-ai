"""Update payload compensation once from four completed commands on each outbound motion."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_delayed_mass as delayed

SOURCE=("embodiment-behavior-clone-detour-delayed-mass-v1.json",
        "a2b8898262cdfe3a9bcdb8ddeeadabd0364e170e8b997de842b2d0fb497f86a5")
fit=delayed.fit
fb=fit.fb


def run(wall, completed=4):
    if completed not in (2,4):
        raise ValueError("Expected two or four completed commands")
    name=f"{wall}mm"
    fixed=fb.dynamics.load(*fit.SOURCE)["cases"][name]
    controls=fb.dynamics.load(*SOURCE)["cases"][name]
    arm=fit.access.tare.beam.section_arm(fit.access.loaded.model.source.matched.inputs()[-2],(50,70,wall))
    rows={}
    for key in ("225","275"):
        receipt={}
        def update(q,tau):
            if q.shape!=(completed+1,6) or tau.shape!=(completed,6) or receipt:
                raise ValueError("Unexpected update count or prefix length")
            receipt.update(fit.estimate(arm,q,tau,1/48))
            receipt["prefix_sha256"]=fb.bc._digest([q.tolist(),tau.tolist()])
            if receipt["estimate_kg"] is None:
                raise ValueError("Unobservable prefix")
            return receipt["estimate_kg"]
        plant_mass=fixed[key]["plant_payload_kg"]
        motion=fit.known.hold.leg.run(wall,plant_payload_kg=plant_mass,payload_update=(completed,update))
        control=fixed[key]["motion"]
        positions=control["motion"]["control_tick_q_rad"][:completed+1]
        applied=control["applied_commands_nm"][:completed]
        if receipt["prefix_sha256"]!=fb.bc._digest([positions,applied]) or motion["initial_state"]!=control["initial_state"]:
            raise ValueError("Live prefix differs from fixed-compensation replay")
        hold=fit.known.hold.run(wall,damping=13.2,arrival=motion,plant_payload_kg=plant_mass,
                                controller_payload_kg=receipt["estimate_kg"])
        rows[key]=dict(fit=receipt,plant_payload_kg=plant_mass,motion=motion,hold=hold,
            comparison_end_ticks={k:r["end_ticks"] for k,r in controls[key]["comparisons"].items()})
    return rows


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_early_mass.v1",source_sha256=SOURCE[1],
        fixed_source_sha256=fit.SOURCE[1],cases=cases,update_before_zero_based_command=4,control_hz=48,
        scope="One causal estimate from five noise-free positions and four applied torques at 48 Hz. "
        "Controller starts at 250 g and immediately adopts the fitted mass before command five, carrying "
        "the same trajectory and integral through first hold. No sensor or processing latency or return replay."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
