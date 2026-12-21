"""Timed first calibration stop on the ranked route, with a common controller."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np

from . import embodiment_behavior_clone_midwall as mid
from . import embodiment_behavior_clone_midwall_integral as history
from . import embodiment_behavior_clone_pose_pairs as planning
from . import embodiment_behavior_clone_load_pair as pair

RANK = ("embodiment-behavior-clone-pose-ranking-v1.json",
        "31d5c94aca1fbafd7a04ba44174d197ed434b4bd819daecc3ef8b4615f0a4897")


def protocol():
    load = mid.fb.dynamics.load
    selected = load(*RANK)["selected_ticks"]
    if selected != [0,36,72]:
        raise ValueError("Changed ranked route")
    poses = load(*pair.SOURCES["poses"])["poses"]
    return selected, [np.array(poses[str(t)]["q_rad"]) for t in selected[:2]],planning.stop_cost(selected)["segment_ticks"][0]


def run(wall):
    ticks,(start,target),n = protocol()
    prior = mid.fb.dynamics.load(history.SOURCE,history.SOURCE_SHA)
    control = prior["cases"][f"{wall}mm"]
    access,fb = mid.access,mid.fb
    _,_,design,_,_,original,_ = access.loaded.model.source.matched.inputs()
    plant = access.tare.beam.section_arm(original,(50,70,wall))
    controller = access.tare.beam.section_arm(original,(50,70,2.5))
    for arm,key in ((plant,"plant_sha256"),(controller,"controller_sha256")):
        if fb.bc._digest(arm.model_dump(mode="json")) != control[key]:
            raise ValueError("Model identity changed")
    stand = np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    delta = access.loaded.model.yaw_delta(plant.link("base_column"),access.loaded.model.source.DENSITY)
    solve = partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    options = dict(steps=4,controller_arm=controller,controller_payload_kg=.25,record_poses=True)
    refs = [fb.dynamics.quintic(start,target,i/n,n/fb.HZ) for i in range(n+1)]
    zero = np.zeros(plant.dof)
    state,motion = access.loaded.simulate(plant,(start,zero),refs,delta,solve,stand,**options)
    arrival = mid.leg.observe(plant,state,target)
    hold = None
    if motion["termination"]=="complete":
        state,hold = access.loaded.simulate(plant,state,[(target,zero,zero)]*73,delta,solve,stand,hold=True,**options)
    return dict(plant_sha256=control["plant_sha256"],controller_sha256=control["controller_sha256"],
        arrival=arrival,motion=motion,hold=hold,final=mid.leg.observe(plant,state,target),
        release_eligible=hold is not None and hold["termination"]=="confirmed")


def study():
    selected,(start,target),n = protocol()
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return mid.fb.bc.seal(dict(schema="daedalus.bc_ranked_stop.v1",rank_archive_sha256=RANK[1],
        pose_archive_sha256=pair.SOURCES["poses"][1],controller_archive_sha256=history.SOURCE_SHA,
        ranked_ticks=selected,leg_ticks=n,leg_duration_s=n/48,hold_budget_ticks=72,
        plant_hz=192,controller_hz=48,controller_wall_mm=2.5,payload_kg=.25,payload_center_tool_m=[0,0,0],
        start_q_rad=start.tolist(),target_q_rad=target.tolist(),cases=cases,
        scope="First leg only, rest-to-rest quintic retimed by archived speed/acceleration rule. "
              "Identical computed torque PD controller, no integral action. Gate uses TCP position and speed. "
              "Sampled outer-box clearances; no contact dynamics, measured sensors or uncertain-load sweep."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
