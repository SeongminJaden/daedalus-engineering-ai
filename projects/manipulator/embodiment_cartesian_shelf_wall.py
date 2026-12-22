"""Matched wall-specific rigid feedback and sampled beam loads on the frozen shelf path."""
from concurrent.futures import ProcessPoolExecutor
import json

from physics.dynamics.inertia import link_inertia
from . import embodiment_cartesian_shelf_peak_refinement as refinement
from .embodiment_fixture_section_screen import section_arm

structure = refinement.structure
base = structure.base
CATALOG = ("embodiment-development-wall-screen-v1.json",
           "d049b6b037dd80b4ae6a804851534d477ab4a151f8f08010db08f3e8af15e71c")
digest = base.retime.policy.learned.bc._digest


def evaluate(wall, design, case, route, prior, motion):
    bc = base.retime.policy.learned.bc
    reference = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    arm = section_arm(reference,(50,70,wall))
    sha = digest(arm.model_dump(mode="json"))
    props = structure.section(arm)
    trial = route["policies"]["clone"]
    inertia = link_inertia(arm.link("forearm"),2700.).tolist()
    if (sha != design["design_sha256"] or props["mass_kg"] != design["mass_kg"]
        or inertia != design["inertia_com_kg_m2"] or digest(trial) != case["reference_sha256"]
        or digest(reference.model_dump(mode="json")) != case["design_sha256"]):
        raise ValueError("Unmatched design, rigid-body mass properties or reference")
    dt = prior["segment_s"]
    runs = []
    for archived, control in zip(prior["runs"],motion["runs"],strict=True):
        hz = control["plant_hz"]
        if digest(control) != archived["source_run_sha256"] or hz != archived["plant_hz"]:
            raise ValueError("Mismatched structural and tracking controls")
        if wall == 4:
            if sha != case["design_sha256"] or props != case["beam"]:
                raise ValueError("Changed reference wall")
            feedback, beam = control, archived
        else:
            feedback = base.replay(arm,trial,dt,hz,hold_acceleration=structure.slowing.shelf.position.position_acceleration)
            beam = structure.replay(arm,trial,dt,feedback,props)
        refinement.verify_peaks(beam)
        if feedback["sites"][0]!=control["sites"][0]:
            raise ValueError("Changed task start")
        runs.append(dict(plant_hz=hz,source="archived_4mm" if wall==4 else "matched_replay",
                         feedback_sha256=digest(feedback),structural_sha256=digest(beam),sites=feedback["sites"],
                         passes_all=feedback["passes_all"],failure=feedback["failure"],
                         clipped_commands=feedback["clipped_commands"],
                         peak_requested_nm=max(abs(x) for c in feedback["commands"] for x in c["requested_nm"]),
                         max_elbow_residual_nm=beam["max_elbow_residual_nm"],sample_count=len(beam["samples"]),
                         max_deadline_discrepancy_m=beam["max_deadline_discrepancy_m"],peaks=beam["peaks"]))
    return dict(wall_mm=wall,design_sha256=sha,beam=props,inertia_com_kg_m2=inertia,runs=runs)


def study():
    load = base.retime.policy.segments.load
    parent = load(*refinement.SOURCE)
    motion = load(*structure.SOURCE)
    frozen = load(*base.retime.SOURCE)
    designs = load(*CATALOG)
    if any(parent["sources"][k] != v for k,v in (structure.SOURCE,base.retime.SOURCE)):
        raise ValueError("Wrong source lineage")
    case, = (c for c in parent["cases"] if c["forearm_delta_m"]==.02 and c["policy"]=="clone")
    route, = (r for r in frozen["records"] if r["record_id"]==case["record_id"] and r["task_id"]==structure.slowing.shelf.SHELF_ID)
    source_case, = (c for c in motion["cases"] if c["record_id"]==case["record_id"] and c["policy"]=="clone")
    prior, = (t for t in case["trials"] if t["multiplier"]==2)
    baseline, = (t for t in source_case["trials"] if t["multiplier"]==2)
    catalog, = (c for c in designs["cases"] if c["forearm_change_m"]==.02)
    if prior["segment_s"]!=baseline["segment_s"] or [d["wall_mm"] for d in catalog["walls"]]!=[4,3,2]:
        raise ValueError("Changed duration or wall roster")
    with ProcessPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(evaluate,d["wall_mm"],d,case,route,prior,baseline) for d in catalog["walls"]]
        walls = [f.result() for f in futures]
    return dict(schema="daedalus.cartesian_shelf_wall.v1",sources={**parent["sources"],refinement.SOURCE[0]:refinement.SOURCE[1],CATALOG[0]:CATALOG[1]},
                task_id=case["task_id"],split=case["split"],record_id=case["record_id"],policy="clone",
                checkpoint_sha256=frozen["checkpoint_sha256"],reference_sha256=case["reference_sha256"],
                base_design_sha256=case["design_sha256"],segment_s=prior["segment_s"],multiplier=2,
                control_hz=base.CONTROL_HZ,kp=base.fb.KP,kd=base.fb.KD,phase=0,payload_kg=0.,walls=walls,
                scope="One previously evaluated shelf route. Changed wall in both matched rigid plant and controller; fixed reference IK and duration. "
                      "Unloaded clamped beam response at integration boundaries and torque switches. No vibration, structural allowable or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
