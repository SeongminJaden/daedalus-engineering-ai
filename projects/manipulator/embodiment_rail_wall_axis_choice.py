"""Compare two frozen policies at each wall's achieved AK10 commissioning release."""
import json

from core.assembly import forward_kinematics
from . import embodiment_rail_axis_adapter as axis
from . import embodiment_rail_wall_codesign as wall

rail, source = wall.rail, wall.source
AXIS_SHA = "a9a34f021c6a582dadfd1c6fa855ab0d41d7dea557a8a1a3d4af346a388ba8a8"
WALL_SHA = "c764cd968249d1f6a34e922fa77b61ebc62f50d24346cef5b023057b6b0ff58d"
ARCHIVE = rail.ARCHIVE.with_name("embodiment-rail-wall-axis-choice-v1.json")


def same_execution(row, state, goal, command):
    control = row["outcome"]
    if (control is None or command is None or state != row["start"] or goal != row["goal_m"]
            or command != control["decision"]["command_m"] or control["run"] is None):
        return False
    run = control["run"]
    if source.digest(run["trace"]) != run["trace_sha256"] or any(
            run["trace"][0][k] != state[k] for k in rail.STATE):
        raise ValueError("Invalid archived execution")
    return True


def audit():
    pin = source.radial.previous.pinned
    sealed = pin(axis.ARCHIVE, AXIS_SHA)
    pair = pin(wall.ARCHIVE, WALL_SHA)
    def read(name):
        return pin(ARCHIVE.with_name(name), pair["sources"][name])
    baseline = read(rail.ARCHIVE.name)
    old_commission = read(rail.edge.prior.PARENT)["candidate"]
    radial = read(source.radial.ARCHIVE.name)["model"]
    earlier = read("embodiment-radial-lateral-adaptation-v1.json")["adapted_model"]
    octant = read(axis.learned.ARCHIVE.name)["model"]
    model = sealed["model"]
    if (source.digest(model)!=sealed["model_sha256"] or source.digest(octant)!=model["source_octant_sha256"]
            or pair["policy_sha256"]!=source.digest(octant) or earlier["base_sha256"]!=source.digest(radial)
            or pair["task_sha256"]!=source.digest(rail.SITES) or pair["task_sha256"]!=sealed["task_sha256"]
            or pair["limits"]!=sealed["limits"] or pair["mass_cap_kg"]!=1.30 or pair["part"]!=wall.PART
            or pair["sources"][rail.ARCHIVE.name]!=sealed["source_rail_sha256"]):
        raise ValueError("Mismatched task, control, design decision or frozen model")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    drive = rail.edge.prior.transfer.prior.sizing.references()[wall.PART]
    cases = {}
    eligible = []
    for gauge in ("3.5", "4.0"):
        arm = source.transfer.wall.section_arm(donor, (40, 80, float(gauge)))
        properties = source.transfer.wall.properties(arm)
        if properties!=pair["properties"][gauge]:
            raise ValueError("Arm differs from the commissioned design")
        candidate = pair["candidate"] if gauge=="4.0" else old_commission
        move, hold = candidate["movement"], candidate["hold"]
        for phase in (move, hold):
            if source.digest(phase["trace"])!=phase["trace_sha256"]:
                raise ValueError("Invalid commissioning trace")
        if not all(move["checks"][key] for key in wall.commission.MOTION_GATES) or not all(hold["checks"].values()):
            raise ValueError("Unqualified commissioning release")
        start = {k:hold["trace"][-1][k] for k in rail.STATE}
        controls = candidate["legs"] if gauge=="4.0" else baseline["cases"][wall.PART]["legs"]
        if start!=controls[0]["start"]:
            raise ValueError("Leg does not start at this design's release")
        measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        cases[gauge] = dict(design_sha256=properties["design_sha256"],release_sha256=source.digest(start),
                            commissioning_trace_sha256=[move["trace_sha256"],hold["trace_sha256"]],policies={})
        for name in ("octant","axis"):
            def step(state, goal):
                tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                inherited = axis.learned.adapter.infer(radial,earlier,tool,goal)
                original = axis.learned.infer(inherited,octant,tool,goal)
                decision = original
                if name=="axis" and original["command_m"] is None:
                    decision = axis.learned.infer(original,model,tool,goal)
                    if decision["command_m"] is not None:
                        decision = dict(decision,branch="axis_augmented_linear")
                row = next(r for r in controls if r["goal_m"]==goal)
                reuse = same_execution(row,state,goal,decision["command_m"])
                if reuse:
                    control = row["outcome"]
                    task = dict(decision=decision,ik=control["ik"],status=control["status"],run=control["run"])
                else:
                    inertia = drive["ideal_output_rotor_inertia_kg_m2"]
                    task = rail.edge.execute(arm,state,goal,decision,measure,inertia,pair["limits"])
                return dict(task,reused_physics=reuse,request=dict(goal_xyz=goal,tool_xyz=tool))
            legs = rail.sequence(start,step)
            summary = wall.summary(properties,drive["mass_kg"],pair["mass_cap_kg"],move,hold,legs)
            witnesses = []
            for row in legs:
                o = row["outcome"]
                run = o["run"] if o else None
                witnesses.append(dict(site=row["site"],goal_m=row["goal_m"],status=row["status"],
                                      start_sha256=source.digest(row["start"]) if o else None,
                                      request=o["request"] if o else None,decision=o["decision"] if o else None,
                                      reused_physics=o["reused_physics"] if o else None,
                                      trace_sha256=run["trace_sha256"] if run else None,
                                      checks=run["checks"] if run else None,
                                      terminal_error_m=run["terminal_error_m"] if run else None))
            if gauge=="3.5" and name=="axis":
                old = sealed["cases"][wall.PART]
                if [r["trace_sha256"] for r in witnesses]!=[r["outcome"]["run"]["trace_sha256"] for r in old["legs"]]:
                    raise ValueError("Changed 3.5 mm adapted control")
            cases[gauge]["policies"][name] = dict(summary=summary,legs=witnesses)
            if summary["eligible"]:
                eligible.append([gauge,name])
    return dict(schema="daedalus.rail_wall_axis_choice.v1",task_sha256=pair["task_sha256"],drive=wall.PART,
                model_sha256=dict(axis=source.digest(model),octant=source.digest(octant)),cases=cases,
                eligible_wall_mm_policy=eligible,split="reused_rail_development",mass_cap_kg=pair["mass_cap_kg"],
                payload_kg=pair["payload_kg"],limits=pair["limits"],supervised_controls=pair["summaries"],
                sources={wall.ARCHIVE.name:WALL_SHA,axis.ARCHIVE.name:AXIS_SHA,**pair["sources"]})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
