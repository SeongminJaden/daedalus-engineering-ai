"""Paired short/nominal radial-policy evaluation at the second registered arch origin."""
import json

from . import embodiment_arch_two_origin_choice as choice
from . import embodiment_radial_arch_execution as first

transfer, radial, digest = first.transfer, first.radial, first.digest
ARCHIVE = radial.ARCHIVE.with_name("embodiment-radial-origin-pair-v1.json")


def audit():
    pin = radial.previous.pinned
    source = pin(transfer.ARCHIVE, choice.SHA)
    frozen = pin(radial.ARCHIVE, first.RADIAL_SHA)
    model = frozen["model"]
    task = source["task"]
    if (task["split"] != "held_out" or task["xyz_m"][0] != transfer.ORIGIN or task["family"] != "arch"
            or task["task_id"] != digest([task["family"], task["xyz_m"]])
            or task["task_id"] == frozen["rows"][0]["task_id"]
            or any(r["family"] == task["family"] for r in model["training_rows"])
            or digest(model) != frozen["model_sha256"] or source["adapted_sha256"] != frozen["frozen_residual_model_sha256"]
            or source["limits"] != first.settled.prior.LIMITS
            or (source["control_hz"],source["plant_hz"],source["kp"],source["kd"],source["payload_kg"]) != (32,256,36,12,.125)):
        raise ValueError("Task, fit, or protocol mismatch")
    cases = {}
    for name,delta in (("short",-.02),("nominal",0.)):
        case = source["cases"][name]
        donor = radial.bc._changed_forearm_length(radial.bc.build_arm(),delta)
        arm = transfer.wall.section_arm(donor,(40,80,3.5))
        if (digest(donor.model_dump(mode="json")) != case["donor_design_sha256"]
                or transfer.wall.properties(arm) != case["properties"]
                or not case["released"] or not all(v is True for v in case["hold"]["checks"].values())):
            raise ValueError("Design or achieved handoff mismatch")
        state = case["hold"]["terminal"]
        sites = first.execute(arm,first.settled.physics.schedule.stock_evaluator(arm),task["xyz_m"][1:],
                              state,source["limits"],lambda t,g: radial.predict(model,t,g),frozen["model_sha256"])
        if sites[0]["request"]["tool_xyz"] != case["sites"][0]["request"]["tool_xyz"]:
            raise ValueError("Residual comparator started from a different observation")
        cases[name] = dict(design_sha256=case["properties"]["design_sha256"],donor_design_sha256=case["donor_design_sha256"],
                           forearm_mass_kg=case["properties"]["beam"]["mass_kg"],seed_id=case["selected"],
                           handoff=state,handoff_sha256=digest(state),hold_trace_sha256=case["hold"]["trace_sha256"],
                           sites=sites,sequence_pass=all(r["status"]=="passed" for r in sites),
                           residual_sites_sha256=digest(case["sites"]),residual_statuses=[r["status"] for r in case["sites"]])
    return dict(schema="daedalus.radial_origin_pair.v1",task=task,model_sha256=frozen["model_sha256"],
                train_content_sha256=model["train_content_sha256"],cases=cases,
                sources={transfer.ARCHIVE.name:choice.SHA,radial.ARCHIVE.name:first.RADIAL_SHA},
                handoff_s=2.5,leg_duration_s=.5,scope="Reused synthetic held-out origin; finite achieved-state checks",
                **{k:source[k] for k in ("limits","control_hz","plant_hz","kp","kd","payload_kg")})


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
