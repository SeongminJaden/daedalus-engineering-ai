"""Replay one hidden wall endpoint under the unchanged nominal controller and table."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_table_wall as wall

SOURCE=("embodiment-behavior-clone-detour-table-wall-v1.json",
        "31c2b32882a6885a6d5055fb30ef53cf554ae589ee52e5ecd31df388fc38b9c3")


def run_case(case):
    if case not in ("thin","thick"):
        raise ValueError("Expected a registered wall endpoint")
    adoption=wall.adoption
    matrix=adoption.lut.timing.delayed.immediate.estimator.history.prior.matrix
    matched=matrix.reset.matched
    fb=matched.timing.timing.prior.outbound.plant.prior.fb
    archive=fb.dynamics.load(*SOURCE)
    previous=fb.dynamics.load(*wall.SOURCE)["deterministic_evidence"]
    table=fb.dynamics.load(*adoption.SOURCE)["deterministic_evidence"]["table"]
    if archive["source_sha256"]!=wall.SOURCE[1] or fb.bc._digest(table)!=archive["table_sha256"]:
        raise ValueError("Changed wall study or table")
    physical=archive["cases"][case]
    nominal=archive["cases"]["nominal"]
    def lookup(q0,v0,applied,q1):
        setup=dict(archive["nominal_setup"],q0_rad=(np.rint(q0/.0001)*.0001).tolist(),
                   v0_rad_s=v0.tolist(),applied_nm=applied)
        if q1.tolist()!=physical["q1_rad"]:
            raise ValueError("Actual first-interval state mismatch")
        result=adoption.lut.lookup(table,setup,np.rint(q1/.0001)*.0001)
        if result!=physical["lookup"]:
            raise ValueError("Apparent payload estimate differs")
        return result["estimate_kg"]
    trial,kinematics,_=matched.run(zero_integral=True,controller_payload_kg=.25,first_interval_fit=lookup,
                                   fit_delay_ticks=1,plant_wall_case=case)
    geometry=next(g for g in fb.dynamics.load(*matched.timing.timing.prior.outbound.plant.SOURCE)["candidates"]
                  if g["section_design_sha256"]==trial["section_sha256"])
    if (fb.bc._digest(geometry["cases"][case])!=physical["physical_properties_sha256"] or
        trial["rigid_properties_sha256"]!=nominal["physical_properties_sha256"] or
        trial["commands"][0]["applied_nm"]!=previous["run"]["commands"][0]["applied_nm"] or
        trial["initial_state"]!=archive["initial_state"] or trial["command_reference_sha256"]!=previous["run"]["command_reference_sha256"] or
        kinematics!=previous["raw_reference_kinematics_sha256"] or previous["receipt"]["status"]!="adopted"):
        raise ValueError("Unmatched paired replay")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_table_wall_replay.v1",source_sha256=SOURCE[1],
        nominal_replay_sha256=wall.SOURCE[1],table_sha256=archive["table_sha256"],plant_wall_case=case,
        physical_rigid_properties_sha256=physical["physical_properties_sha256"],controller_rigid_properties_sha256=trial["rigid_properties_sha256"],
        physical_payload_kg=.275,initial_controller_payload_kg=.25,controller_mass_from_command_three_kg=physical["lookup"]["estimate_kg"],
        run=trial,comparison=dict(nominal=previous["comparison"]["live_lookup"],endpoint=matrix.metrics(trial["motion"],trial["hold"])),
        scope="Actual endpoint composite inertia throughout outbound and hold, including gravity for the scored residual. "
        "Nominal controller and nominal forearm lookup; timely adoption at command three assumed, no second fit. "
        "Identical initial state, nominal kinematics and external stock geometry; no new structural, latency or hardware qualification."))


if __name__=="__main__":
    print(json.dumps(run_case("thin"),sort_keys=True,indent=2,allow_nan=False))
