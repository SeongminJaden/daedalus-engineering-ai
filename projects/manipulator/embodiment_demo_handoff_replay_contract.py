"""Audit exact-replay inputs and compare rigid joint-space inertia on saved poses.

A saved Cartesian target and a clipped kinematic joint increment do not specify
a torque controller. The 20 Hz inspection tracker consumes velocity and interval
acceleration references and models a 250 g plant. The handoff has zero payload.
No plant is integrated and no missing command, velocity or torque cap is assumed.
"""
import json

import numpy as np
from physics.dynamics.equations import mass_matrix
from physics.dynamics.inertia import link_inertia, parallel_axis
from . import embodiment_demo_handoff_base_grid as grid

SOURCE = ("embodiment-demo-handoff-base-grid-v1.json",
          "baaf8318e6822fe4fd97e996db1415ea8ff6196fe441d5a7e6ea79df58076706")


def study():
    prior = grid.repair.source.choice.prior
    sim = prior.sim
    design = prior.load(*SOURCE)
    handoff = prior.load(*grid.repair.source.choice.SOURCE)
    clone = prior.load(prior.gate.PARENT,prior.gate.PARENT_SHA)
    pair, = [c for c in handoff["cases"] if c["change_m"]==-.02]
    control, = [r for r in clone["runs"] if r["trace_sha256"]==pair["trace_sha256"]]
    if (design["trajectory_group_id"]!=handoff["trajectory_group_id"] or handoff["dt_s"]!=.05
            or handoff["payload_kg"]!=0 or design["source_design_sha256"]!=pair["design_sha256"]):
        raise ValueError("Wrong handoff inputs")
    arms, masses = [], []
    for height in (90.,150.):
        candidate, = [c for c in design["cases"] if (c["width_mm"],c["height_mm"])==(90.,height)]
        arm = sim._changed_forearm_length(sim.build_arm(),-.02)
        arm.link("base_column").genome.section.outer_height_m = height/1000
        if sim._digest(arm.model_dump(mode="json"))!=candidate["design_sha256"]:
            raise ValueError("Section design mismatch")
        arms.append(arm)
        masses.append(candidate["mass_kg"])
    spatial = []
    for arm,mass in zip(arms,masses,strict=True):
        link = arm.link("base_column")
        com = link.com_local()
        center = link_inertia(link,design["density_kg_m3"])
        cross = np.cross(com,np.eye(3)).T
        matrix = np.block([[parallel_axis(center,mass,com),mass*cross],[-mass*cross,mass*np.eye(3)]])
        spatial.append(dict(com_local_m=com.tolist(),inertia_at_com_kg_m2=center.tolist(),matrix=matrix.tolist()))
    inertia = {}
    branches = {}
    for name, suffix in (("clone",control["rows"][pair["switch_tick"]:]),("teacher",pair["teacher_rows"])):
        joined = []
        for r,ref in zip([pair["boundary"],*suffix], design["branches"][name],strict=True):
            q = r["q_rad"]
            key = sim._digest([pair["design_sha256"],q])
            if key!=ref["pose_id"] or r["tick"]!=ref["tick"]:
                raise ValueError("Pose roster mismatch")
            if key not in inertia:
                matrices = [mass_matrix(a,q,design["density_kg_m3"]) for a in arms]
                delta = matrices[1]-matrices[0]
                if np.count_nonzero(delta)!=1 or delta[0,0]<=0:
                    raise ValueError("Expected isolated root yaw inertia change")
                inertia[key] = dict(yaw_inertia_kg_m2=[float(m[0,0]) for m in matrices],delta_kg_m2=float(delta[0,0]))
            joined.append(dict(tick=r["tick"], time_s=r["time_s"], pose_id=key, source_row_sha256=sim._digest(r),
                               kinematic_goal_error_m=r["error_m"], dynamic_error_m=None,
                               applied_torque_nm=None, dynamic_clipped=None))
        branches[name] = dict(rows=joined,command_count=len(suffix),
                              command_target_count=sum("command_m" in r for r in suffix),
                              interval_acceleration_count=sum("interval_qdd_rad_s2" in r for r in suffix),
                              requested_torque_count=sum("requested_nm" in r for r in suffix),
                              applied_torque_count=sum("applied_nm" in r for r in suffix))
    return dict(schema="daedalus.demo_handoff_replay_contract.v1",scope=__doc__,status="unassessed_missing_torque_control_contract",
                required_inputs=["documented Cartesian-command to torque-servo reference mapping and timing",
                                 "initial dynamic velocity convention and zero-payload controller/plant configuration",
                                 "registered controller gains, torque clamp, plant step and integrator"],
                sources={SOURCE[0]:SOURCE[1],**design["sources"]},base_mass_kg=masses,
                base_spatial_inertias=spatial, spatial_twist_order="angular then linear, local base-column proximal origin",
                spatial_inertia_delta=(np.array(spatial[1]["matrix"])-spatial[0]["matrix"]).tolist(),
                design_sha256=[sim._digest(a.model_dump(mode="json")) for a in arms],branches=branches,inertia=inertia,
                clone_outside_hull_updates=pair["clone_outside_hull_updates"],split=handoff["split"],
                trajectory_group_id=handoff["trajectory_group_id"],density_kg_m3=design["density_kg_m3"])


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
