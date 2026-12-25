"""Bidirectional two-stop inspections without the independent-site reset."""
import json
from core.assembly import forward_kinematics
from . import embodiment_shim_tab_transfer as parent

axis,source,rail = parent.axis,parent.source,parent.rail
SHA = "35b7413e38ac67608c2e849d5e381189dac9c73e7defe007a82791251829be43"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-shim-tab-order-v1.json")


def handoff(first):
    if first["status"]!="passed":
        return None
    r = first["run"]
    if (r["trace"][-1]["tick"]!=16 or not all(r["checks"].values()) or source.digest(r["trace"])!=r["trace_sha256"]
            or any(r["trace"][0][k]!=first["start"][k] for k in rail.STATE)):
        raise ValueError("Invalid first-leg evidence")
    return {k:r["trace"][-1][k] for k in rail.STATE}


def audit():
    pin = source.radial.previous.pinned
    previous = pin(parent.ARCHIVE,SHA)
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in previous["sources"].items()}
    model = docs[axis.ARCHIVE.name]["model"]
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    pair = docs[parent.prior.prior.wall.ARCHIVE.name]
    if (source.digest(model)!=previous["policy_sha256"] or source.digest(octant)!=model["source_octant_sha256"]
            or source.digest(radial)!=earlier["base_sha256"] or previous["goals_world_m"]!=parent.SITES
            or previous["limits"]!=pair["limits"]):
        raise ValueError("Policy, task or controller changed")
    train_bank = axis.edge.exclusions([docs["embodiment-behavior-clone-train-v1.json"],
                                      docs["embodiment-radial-lateral-adaptation-v1.json"]["training"],
                                      docs[axis.learned.ARCHIVE.name]["training_records"],
                                      docs[axis.ARCHIVE.name]["derived_training_records"]])
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases = {}
    for wall,protocols in previous["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        design = source.transfer.wall.properties(arm)["design_sha256"]
        measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        cases[wall] = {}
        episodes = {previous["episodes"][i]["site"]:(i,previous["episodes"][i]) for i in protocols["own_commissioned"]["episodes"]}
        for first,second in (("tab_a","tab_b"),("tab_b","tab_a")):
            eid,old = episodes[first]
            goal = parent.SITES[second]
            if old["design_sha256"]!=design or source.digest(old["start"])!=protocols["own_commissioned"]["start_sha256"]:
                raise ValueError("Wrong first-leg design or release")
            start = handoff(old)
            outcome = None
            if start is not None:
                tool = forward_kinematics(arm,start["q_rad"]).tool_position().tolist()
                axis.edge.reject_overlap(goal,tool,train_bank)
                base = axis.learned.adapter.infer(radial,earlier,tool,goal)
                inherited = axis.learned.infer(base,octant,tool,goal)
                decision = axis.learned.infer(inherited,model,tool,goal)
                if decision is not inherited and decision["command_m"] is not None:
                    decision = dict(decision,branch="axis_augmented_linear")
                outcome = rail.edge.execute(arm,start,goal,decision,measure,pair["rotor_inertia_kg_m2"],previous["limits"])
                outcome["request"] = dict(tool_xyz=tool,goal_xyz=goal)
                if outcome["run"] is not None:
                    run = outcome["run"]
                    if source.digest(run["trace"])!=run["trace_sha256"] or any(run["trace"][0][k]!=start[k] for k in rail.STATE):
                        raise ValueError("Second-leg start mismatch")
            status = outcome["status"] if outcome else "blocked"
            cases[wall][first+"_then_"+second] = dict(design_sha256=design,first_episode_id=eid,first_status=old["status"],
                first_trace_sha256=old["run"]["trace_sha256"] if old["run"] else None,second_reset_control_id=episodes[second][0],
                reset_control_status=episodes[second][1]["status"],second_status=status,second_start=start,second_outcome=outcome,
                passed_sites=int(old["status"]=="passed")+int(status=="passed"),required_sites=2,route_pass=status=="passed")
    return dict(schema="daedalus.shim_tab_order.v1",parent_sha256=SHA,cases=cases,policy_sha256=source.digest(model),
                sites=parent.SITES,task_sha256=previous["task_sha256"],split="reused_shim_sites_new_ordered_protocol",
                drive=previous["drive"],payload_kg=previous["payload_kg"],deadlines_from_release_s=[.5,1.],
                tracking_limits=previous["limits"],both_orders_passing_walls=[w for w,c in cases.items() if all(r["route_pass"] for r in c.values())])


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
