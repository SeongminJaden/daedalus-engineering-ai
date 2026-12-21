"""Return from each revised first hold using its frozen early payload estimate."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_return as leg
from . import embodiment_behavior_clone_detour_two_gain as gain

SOURCE=("embodiment-behavior-clone-detour-two-gain-v1.json",
        "5ea4b503ddaf469f3e4e5c3b243a445c2b675eb745798e7cba3dbbc5bdb788a2")
fb=leg.hold.fb


def run(wall):
    name=f"{wall}mm"
    holds=fb.dynamics.load(*SOURCE)
    estimates=fb.dynamics.load(*gain.SOURCE)
    if holds["source_sha256"]!=gain.SOURCE[1]:
        raise ValueError("Changed estimate lineage")
    cases={}
    for key,record in holds["cases"][name].items():
        old=estimates["cases"][name][key]
        fit=old["fit"]["estimate_kg"]
        if fit!=record["controller_mass_kg"] or fb.bc._digest(old["motion"])!=record["outbound_sha256"]:
            raise ValueError("Different fitted mass or outbound trajectory")
        release=record["hold"]
        result=leg.from_release(wall,release,plant_payload_kg=old["plant_payload_kg"],controller_payload_kg=fit)
        cases[key]=dict(plant_payload_kg=old["plant_payload_kg"],controller_payload_kg=fit,
                        source_release_sha256=fb.bc._digest(release),motion=result)
    return cases


def study():
    start,target,n=leg.protocol()
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_two_return.v1",cases=cases,source_sha256=SOURCE[1],
        estimate_source_sha256=gain.SOURCE[1],control_hz=48,plant_hz=192,leg_updates=n,
        start_q_rad=start.tolist(),target_q_rad=target.tolist(),scope="Original return quintic and moving "
        "gains. Plant retains its physical payload; controller retains the two-command fit and the last "
        "first-hold integral acceleration. Sampled clearance and substep travel checks. No destination hold or beam assessment."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
