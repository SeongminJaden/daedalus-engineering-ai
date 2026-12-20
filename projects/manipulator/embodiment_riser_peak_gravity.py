"""Stationary gravity counterfactual at the slower riser's replayed displacement peak."""
import json
import numpy as np

from . import embodiment_riser_time_scale as slower
from . import embodiment_fixture_section_screen as beam
from .embodiment_fixture_section_ramp import ref, BEAM_SHA

PARENT = "embodiment-riser-time-scale-v1.json"
PARENT_SHA = "17b5a501c41cd9cba22b59d7639db0596b65cc52a2bda00e141fb22c410090c9"
VECTORS=("total_root_force_n","total_root_moment_nm","beam_displacement_m","support_displacement_m","tool_displacement_m")


def difference(moving,gravity):
    return {key:(np.asarray(moving[key])-gravity[key]).tolist() for key in VECTORS}


def scenario(arm,dims,state,mass,com,ga,k,limit):
    row={}
    def components(_,link,moment,static,coef):
        support=coef/k
        row.update(beam_displacement_m=static.tolist(),support_displacement_m=support.tolist(),
                   tool_displacement_m=(static+support).tolist())
    outcome=beam.assess(arm,dims,dict(states=[state],physical_payload_kg=mass),com,ga,k,limit,observe=components)
    args=[np.asarray(state[key]) for key in ("q_rad","velocity_rad_s","acceleration_rad_s2")]
    wrench=beam.loads(beam.section_arm(arm,dims),*args,mass,com)
    row.update({name:wrench[name] for name in VECTORS[:2]})
    row.update(norm_m=float(np.linalg.norm(row["tool_displacement_m"])),passes_at_specified_support=outcome["specified_support_passes"],
               minimum_effective_nm_rad=outcome["minimum_nm_rad"])
    return row


def study():
    parent=ref.frozen(PARENT,PARENT_SHA)
    peak=parent["peak"]
    states=[]
    def capture(state,*_):
        if state["tick"]==peak["tick"]:
            states.append(state)
    replay=slower.study(observe=capture)
    if json.loads(json.dumps(replay,allow_nan=False))!=parent:
        raise ValueError("Complete replay differs from pinned slower trajectory")
    state,=states
    manifest,protocol=slower.runner.cmds.qualification.assets()
    _,design,arm=next(t for t in slower.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=protocol["embodiment"]["reference_candidate_sha256"]:
        raise ValueError("Unexpected reference arm")
    spec=ref.load_spec((ref.ROOT/"embodiment-task-family-v1.json").read_bytes())
    mass=spec["evaluator_only"]["physical_payload_kg"]
    com=protocol["controller"]["known_payload_center_tool_m"]
    mesh=ref.frozen("embodiment-fixture-beam-convergence-v1.json",BEAM_SHA)
    ga=mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]
    k=parent["limits"]["nominal_nm_rad"]*(1-parent["limits"]["loss_fraction"])
    limit=parent["limits"]["displacement_limit_m"]
    dims=(80,100,parent["condition"]["physical_wall_mm"])
    moving=scenario(arm,dims,state,mass,com,ga,k,limit)
    if moving["tool_displacement_m"]!=peak["tool_vector_local_m"] or moving["norm_m"]!=peak["displacement_m"]:
        raise ValueError("Moving peak differs")
    zeros=[0.]*arm.dof
    gravity=scenario(arm,dims,dict(state,velocity_rad_s=zeros,acceleration_rad_s2=zeros),mass,com,ga,k,limit)
    motion=difference(moving,gravity)
    return dict(schema="daedalus.riser_peak_gravity.v1",use="exploratory_reuse",source_sha256={PARENT:PARENT_SHA,
                "embodiment-fixture-beam-convergence-v1.json":BEAM_SHA},full_replay_equal=True,
                replayed_samples=parent["sample_count"],task_sha256=parent["task_sha256"],physical_payload_kg=mass,
                payload_com_tool_m=com,support_nm_rad=k,displacement_limit_m=limit,state=state,frame="forearm local",
                moving=moving,stationary_gravity=gravity,motion_dependent=motion,
                motion_displacement_norm_m=float(np.linalg.norm(motion["tool_displacement_m"])),
                moving_minus_stationary_norm_m=moving["norm_m"]-gravity["norm_m"],
                scope="One previously scored trajectory sample. Stationary evaluation retains the identical pose, "
                      "geometry, gravity, payload and support. Motion-dependent terms are signed vector differences. "
                      "This counterfactual does not predict a full stationary trajectory or compliant transient dynamics.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
