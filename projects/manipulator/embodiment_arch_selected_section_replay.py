"""Run frozen adapted arch feedback on both selected forearm sections after static preparation."""
import json
from core.assembly import forward_kinematics
from . import embodiment_arch_commissioning_rest as rest

SHA = "8efbab37e4f5982bb9a7ffd064fa6b310f5655217c6a48cc8de3c03a7346ef74"
ARCHIVE = rest.ARCHIVE.with_name("embodiment-arch-selected-section-replay-v1.json")
wall = rest.wall
prior = wall.parent.prior


def audit():
    pin = prior.source.pinned
    prep = pin(rest.ARCHIVE, SHA)
    control = pin(wall.parent.ARCHIVE,wall.straight.SHA)
    fitted = pin(prior.source.ARCHIVE,prior.SHA)
    model = fitted["model"]
    if (prep["sources"][wall.parent.ARCHIVE.name] != wall.straight.SHA or prep["task"] != control["task"]
        or prep["policy_sha256"] != control["adapted_sha256"] or wall.parent.bc._digest(model)!=prep["policy_sha256"]
        or prep["limits"]!=prior.LIMITS or prep["payload_kg"]!=prior.physics.loaded.MASS
        or tuple(control[k] for k in ("kp","kd","control_hz","plant_hz","periods_per_leg"))!=(36,12,32,256,16)):
        raise ValueError("Mismatched task, frozen policy, load or clock")
    cases = {}
    for name,c in prep["cases"].items():
        key = c["selected"]
        if key != "40x80x3.5/folded" or key != rest.select(c["options"]):
            raise ValueError("Unexpected preparation selection")
        selected = c["options"][key]
        donor = control["cases"][name]
        q = selected["end_rad"]
        orig = wall.parent.bc._changed_forearm_length(wall.parent.bc.build_arm(),donor["forearm_change_m"])
        arm = wall.section_arm(orig,(40,80,3.5))
        props = wall.properties(arm)
        first = donor["rows"][0]
        tcp = forward_kinematics(arm,q).tool_position().tolist()
        measure = prior.physics.schedule.stock_evaluator(arm)
        stock = measure(dict(tick=0,q_rad=q))["pairs"]
        if (props["design_sha256"]!=c["design_sha256"]["40x80x3.5"] or not selected["summary"]["sampled_pass"]
            or q!=first["run"]["start"]["q_rad"] or tcp!=first["request"]["tool_xyz"]
            or wall.parent.bc._digest(stock)!=selected["rows"][-1]["stock_sha256"]
            or wall.parent.bc._digest(orig.model_dump(mode="json"))!=donor["design_sha256"]):
            raise ValueError("Design, stock or initial FK mismatch")
        rows = prior.branch(arm,model,"adapted",prep["task"]["xyz_m"],q,measure)
        if rows[0]["request"]!=first["request"] or rows[0]["decision"]!=first["decision"]:
            raise ValueError("Initial policy inference differs from donor")
        wall.parent.seq.verify(rows,rows[0],prep["task"]["xyz_m"])
        cases[name] = dict(selection=key,properties=props,original_design_sha256=donor["design_sha256"],
                           original_rows_sha256=wall.parent.bc._digest(donor["rows"]),
                           initial_q_rad=q,initial_tcp_m=tcp,rows=rows,sequence_pass=all(r["status"]=="passed" for r in rows))
    return dict(schema="daedalus.arch_selected_section_replay.v1",sources={rest.ARCHIVE.name:SHA,
                wall.parent.ARCHIVE.name:wall.straight.SHA,prior.source.ARCHIVE.name:prior.SHA},cases=cases,
                preparation_dynamic=None,**{k:control[k] for k in ("task","adapted_sha256","baseline_sha256",
                "limits","payload_kg","kp","kd","control_hz","plant_hz","periods_per_leg")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
