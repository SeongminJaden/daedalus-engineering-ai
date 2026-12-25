"""Two authored noncontact seam fiducial targets evaluated from separate commissioned arm states."""
import json
import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_radial_arch_wall_transfer as transfer

source = transfer.source
SPEC = dict(family="seam_gauge", version=1, split="authored_evaluation", frame="world", position_unit="m",
            world_from_arm_base=np.eye(4).tolist(), goals_m=[[.460,.180,.020],[.460,.205,.020]],
            site_names=["first_fiducial","lateral_fiducial"], ticks_per_goal=16,
            provenance="Two authored positions for a noncontact 25 mm lateral gauge, fixed before policy evaluation",
            permitted_use=["synthetic_evaluation","reproducibility"])
PINS = {
    "radial-arch-wall-commissioning":"4e0c5b1bce417560af670cf8821b36f59424e0f69801d72bfed0e50564f7d387",
    "arch-settled-handoff":"20a6abc2b3a56a9b7f97b9b50a7c777fa7efc4b88ff404cbed4e33fb3fe1018c",
    "radial-arch-execution":transfer.BASELINE_SHA,
    "radial-gain-transfer":source.RADIAL_SHA,
    "behavior-clone-train":"3528aa17fb734df1f36b522756b179d69d43f53add5c5bef598bc07a3c57d093",
}


def verify_task(spec, train, model):
    source.radial.bc.verify(train)
    training_goals=[sample["goal_xyz"] for ep in train["episodes"] for sample in ep["samples"]]
    if (spec["family"] in {ep["task"]["family"] for ep in train["episodes"]}|{"arch","vertical_approach","shelf_lift"}
            or any(g in training_goals or any(g in e["task"]["xyz_m"] for e in train["episodes"]) for g in spec["goals_m"])
            or spec["split"]!="authored_evaluation" or len(spec["goals_m"])!=2
            or train["content_sha256"]!=model["train_content_sha256"]
            or not all(e["task"]["split"]=="train" for e in train["episodes"])
            or spec["world_from_arm_base"]!=np.eye(4).tolist() or spec["ticks_per_goal"]!=source.settled.N):
        raise ValueError("Task, training split, frame or clock conflict")


def audit():
    pin=source.radial.previous.pinned
    thick,settled,thin,fit,train=[pin(source.ARCHIVE.with_name(f"embodiment-{name}-v1.json"),sha) for name,sha in PINS.items()]
    model=fit["model"]
    verify_task(SPEC,train,model)
    control=settled["cases"]["short"]
    if (not thick["route_pass"] or thick["block_reason"] or not control["released"]
            or not all(control["hold"]["checks"].values()) or not all(thick["hold"]["checks"].values())
            or thin["handoff"]!=control["hold"]["terminal"] or thick["achieved_handoff"]!=thick["hold"]["terminal"]
            or any(thin[k]!=thick[k] or thin[k]!=settled[k] for k in ("task","control_hz","plant_hz","limits","payload_kg","kp","kd"))
            or source.digest(model)!=thick["model_sha256"] or fit["model_sha256"]!=thick["model_sha256"]):
        raise ValueError("Commissioning handoff, policy or plant protocol mismatch")
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases={}
    for gauge,hold,design_id in ((3.5,control["hold"],control["design_sha256"]),(4.,thick["hold"],thick["candidate_properties"]["design_sha256"])):
        arm=source.transfer.wall.section_arm(donor,(40,80,gauge))
        props=source.transfer.wall.properties(arm)
        state=hold["terminal"]
        if props["design_sha256"]!=design_id or hold["deadline_s"]!=2.5 or state["tick"]!=16:
            raise ValueError("Changed wall or achieved release clock")
        rows=source.execute(arm,source.settled.physics.schedule.stock_evaluator(arm),SPEC["goals_m"],state,thin["limits"],
                            lambda tool,goal:source.radial.predict(model,tool,goal),fit["model_sha256"])
        transfer.validate_chain(rows,state,SPEC["goals_m"])
        if rows[0]["request"]["tool_xyz"]!=forward_kinematics(arm,state["q_rad"]).tool_position().tolist():
            raise ValueError("Invalid initial observation")
        cases[str(gauge)]=dict(design_sha256=design_id,forearm_mass_kg=props["beam"]["mass_kg"],
                               start={k:state[k] for k in transfer.STATE},hold_trace_sha256=hold["trace_sha256"],sites=rows,
                               task_completed=all(r["status"]=="passed" for r in rows))
    return dict(schema="daedalus.radial_seam_gauge.v1",task=SPEC,task_sha256=source.digest(SPEC),sources=PINS,
                model_sha256=fit["model_sha256"],train_content_sha256=train["content_sha256"],
                training_families=sorted({e["task"]["family"] for e in train["episodes"]}),cases=cases,
                **{k:thin[k] for k in ("control_hz","plant_hz","limits","payload_kg","kp","kd")},
                start_clock_s=2.5,scope="Authored synthetic point tracking after reused commissioning; no contact or sensor model")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
