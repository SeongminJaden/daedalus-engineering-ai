"""One-interval payload bias under hidden wall variation and an unchanged nominal lookup."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_table_adoption as adoption

SOURCE=("embodiment-behavior-clone-detour-table-adoption-v1.json",
        "709c9f5b0e910cb92f7b185f914c72a7eaa8ef45b4e295195b13bf914655bd86")


def study():
    fit=adoption.lut.timing.delayed.immediate.estimator
    out=fit.history.prior.matrix.reset.matched.timing.timing.prior.outbound
    fb,access=out.leg.hold.fb,out.leg.hold.access
    read=fb.dynamics.load
    parent=read(*SOURCE)["deterministic_evidence"]
    archive=read(*adoption.SOURCE)["deterministic_evidence"]
    table=archive["table"]
    run=parent["run"]
    shape=next(c for c in read(*out.plant.SOURCE)["candidates"] if c["dimensions_mm"]==[70,100,1.4])
    arm=access.tare.beam.section_arm(access.loaded.model.source.matched.inputs()[-2],shape["dimensions_mm"])
    q0,v0=(np.asarray(run["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    first=run["commands"][0]
    applied=np.asarray(first["applied_nm"])
    actual_mass=run["payload_kg"]
    if (fb.bc._digest(table)!=parent["table_sha256"] or parent["source_sha256"]!=adoption.SOURCE[1]
            or actual_mass!=.275 or first["controller_payload_kg"]!=.25):
        raise ValueError("Unexpected table or initial conditions")
    nominal=shape["cases"]["nominal"]
    m,g,c=out.plant.plant_terms(arm,q0,v0,nominal,.25)
    requested=m@first["demanded_acceleration_rad_s2"]+g+c
    if not np.array_equal(np.clip(requested,-10,10),applied):
        raise ValueError("Nominal controller did not reproduce first applied torque")
    quant=lambda q:np.rint(q/.0001)*.0001
    setup=dict(section_sha256=fb.bc._digest(arm.model_dump(mode="json")),rigid_properties_sha256=fb.bc._digest(nominal),
               point_payload_tool_m=[0.,0.,0.],density_kg_m3=2700.,integrator="explicit-midpoint",plant_hz=192,
               substeps=4,bin_rad=.0001,grid_origin_rad=0.,q0_rad=quant(q0).tolist(),v0_rad_s=v0.tolist(),
               applied_nm=applied.tolist())
    rows={}
    for case in ("thin","nominal","thick"):
        props=shape["cases"][case]
        # Initial physical state is unrounded. Only the lookup's position inputs are quantized.
        q1=fit.predict_pose(arm,props,q0,v0,applied,actual_mass)
        observation=quant(q1)
        estimated=adoption.lut.lookup(table,setup,observation)
        if case=="nominal" and (q1.tolist()!=run["motion"]["control_tick_q_rad"][1] or estimated!=parent["receipt"]["result"]):
            raise ValueError("Nominal trajectory or estimate differs")
        rows[case]=dict(wall_mm=props["wall_mm"],assembly_mass_kg=props["mass_kg"],physical_properties_sha256=fb.bc._digest(props),
                        q1_rad=q1.tolist(),observed_q1_rad=observation.tolist(),lookup=estimated,
                        exactly_matches_table_model=fb.bc._digest(props)==setup["rigid_properties_sha256"],
                        apparent_payload_error_g=1000*(estimated["estimate_kg"]-actual_mass))
    for row in rows.values():
        row["estimate_shift_from_nominal_g"]=1000*(row["lookup"]["estimate_kg"]-rows["nominal"]["lookup"]["estimate_kg"])
    return fb.bc.seal(dict(schema="daedalus.bc_detour_table_wall.v1",source_sha256=SOURCE[1],
        table_source_sha256=adoption.SOURCE[1],table_sha256=parent["table_sha256"],composite_source_sha256=out.plant.SOURCE[1],
        nominal_setup=setup,initial_state=run["initial_state"],physical_payload_kg=actual_mass,initial_controller_payload_kg=.25,
        cases=rows,scope="Four midpoint substeps at the common unrounded physical initial state and fixed nominal "
        "torque. Only actual forearm mass, COM and inertia change to archived tube-wall cases. Lookup retains "
        "the declared nominal model under deliberately unobserved manufacturing variation. If actual properties "
        "are furnished for compatibility, nonnominal tables must be rejected. First observation only; no subsequent "
        "commands, inferred wall classification, universal error bound or physical measurement."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
