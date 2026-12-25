"""Frozen octant adapter evaluated on a three-lug fixture inspection family."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_panel_octant_adapter as learned

panel = learned.panel
prior = panel.prior
source = panel.source
SHA = "356abffa587b097449bd7c3f3e06b9d29b46d445e7dbbe606790a3f867f74fed"
GOALS = {"upper_lug":[.458,.192,.029],"lower_lug":[.441,.169,.012],"far_lug":[.470,.200,.036]}
ARCHIVE = source.ARCHIVE.with_name("embodiment-octant-fixture-edge-v1.json")


def coordinates(value):
    return isinstance(value,list) and len(value)==3 and all(isinstance(v,(int,float)) for v in value)


def exclusions(documents):
    goals,displacements = set(),set()
    def visit(node):
        if isinstance(node,dict):
            for key in ("goal_m","goal_xyz"):
                goal = node.get(key)
                if coordinates(goal):
                    goals.add(tuple(goal))
                    for tk in ("tool_xyz","tool_m"):
                        if coordinates(node.get(tk)):
                            displacements.add(tuple(np.subtract(goal,node[tk])))
            if coordinates(node.get("delta_mm")):
                displacements.add(tuple(np.array(node["delta_mm"])/1000))
            for key in ("xyz_m","goals_m","independent_sites_m"):
                for site in node.get(key,[]) if isinstance(node.get(key),list) else []:
                    if coordinates(site):
                        goals.add(tuple(site))
            for value in node.values():
                visit(value)
        elif isinstance(node,list):
            for value in node:
                visit(value)
    visit(documents)
    return sorted(goals), sorted(displacements)


def reject_overlap(goal,tool,bank):
    for values,candidate in zip(bank,(goal,np.subtract(goal,tool))):
        if len(values) and np.any(np.all(np.isclose(values,candidate,atol=1e-12,rtol=0),axis=1)):
            raise ValueError("Overlapping goal or achieved-start request displacement")


def execute(arm,state,goal,decision,measure,inertia,limits):
    task = dict(decision=decision,status="abstained",ik=None,run=None)
    if decision["command_m"] is None:
        return task
    ik = source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
    task.update(ik=ik,status="ik_failed")
    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
        run = prior.transfer.replay(arm,measure,state,ik["retarget_q_rad"],goal,limits,inertia,inertia)
        task.update(run=run,status="passed" if run["passed"] else "failed")
    return task


def audit():
    pin = source.radial.previous.pinned
    sealed = pin(learned.ARCHIVE,SHA)
    model = sealed["model"]
    if source.digest(model)!=sealed["model_sha256"] or source.digest(sealed["training_records"])!=model["augmented_sha256"]:
        raise ValueError("Frozen octant model mismatch")
    development = pin(panel.ARCHIVE,learned.PARENT_SHA)
    pins = dict(development["sources"])
    pins[panel.ARCHIVE.name] = learned.PARENT_SHA
    pins[learned.ARCHIVE.name] = SHA
    pins["embodiment-radial-seam-gauge-v1.json"] = learned.adapter.SEAM_SHA
    def read(name):
        return pin(source.ARCHIVE.with_name(name),pins[name])
    parents,ak80 = read(prior.PARENT), read(panel.choice.PARENT)
    adaptation = read("embodiment-radial-lateral-adaptation-v1.json")
    radial = read(source.radial.ARCHIVE.name)
    train = read("embodiment-behavior-clone-train-v1.json")
    corpus = [sealed,development,parents,ak80,adaptation,radial,train,read(prior.ARCHIVE.name),read("embodiment-radial-seam-gauge-v1.json")]
    bank = exclusions(corpus)
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    old_model = adaptation["adapted_model"]
    if (props["design_sha256"]!=sealed["design_sha256"] or source.digest(old_model)!=sealed["old_policy_sha256"]
            or source.digest(radial["model"])!=old_model["base_sha256"] or development["limits"]!=ak80["limits"]):
        raise ValueError("Different parent model, protocol or design")
    parts = prior.transfer.prior.sizing.references()
    measure = prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    cases = {}
    for part,episode in ((panel.choice.AK10,parents["candidate"]),(panel.choice.AK80,ak80)):
        state = prior.release_state(episode,parents["rows"][part]["phase_trace_sha256"])
        if source.digest(state)!=sealed["cases"][part]["start_sha256"]:
            raise ValueError("Different commissioning release")
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        for goal in GOALS.values():
            reject_overlap(goal,tool,bank)
        sites = {}
        groups = {k:{} for k in ("baseline","octant")}
        for name,goal in GOALS.items():
            original = learned.adapter.infer(radial["model"],old_model,tool,goal)
            adapted = learned.infer(original,model,tool,goal)
            runs = {}
            for label,decision in (("baseline",original),("octant",adapted)):
                if label=="octant" and original==adapted:
                    task = runs["baseline"]
                else:
                    task = execute(arm,state,goal,decision,measure,parts[part]["ideal_output_rotor_inertia_kg_m2"],development["limits"])
                runs[label] = task
                groups[label][name] = panel.choice.summarize(dict(episode,task=task),parts[part],props["beam"]["mass_kg"],
                                                           shoulder,development["mass_cap_kg"])
            sites[name] = dict(request=dict(tool_xyz=tool,goal_xyz=goal),baseline=runs["baseline"],
                               octant=runs["octant"] if original!=adapted else None,reused_baseline=original==adapted)
        cases[part] = dict(start=state,start_sha256=source.digest(state),sites=sites,site_summaries=groups)
    decisions = {}
    for label in ("baseline","octant"):
        rows = {k:panel.grouped(c["site_summaries"][label],tuple(GOALS)) for k,c in cases.items()}
        decisions[label] = dict(rows=rows,frontier=panel.choice.frontier(rows))
    return dict(schema="daedalus.octant_fixture_edge.v1",family="fixture_edge_inspection",split="authored_held_out",
                frame="world_coincident_with_arm_base",goals_m=GOALS,goal_group_sha256=source.digest(GOALS),sources=pins,
                overlap_checked_unique_goals=len(bank[0]),overlap_checked_unique_displacements=len(bank[1]),
                overlap_bank_sha256=source.digest(bank),policy_sha256=sealed["model_sha256"],baseline_sha256=sealed["old_policy_sha256"],
                design_sha256=props["design_sha256"],limits=development["limits"],mass_cap_kg=development["mass_cap_kg"],
                control_hz=32,plant_hz=256,deadline_from_release_s=.5,payload_kg=.125,cases=cases,decisions=decisions,
                installed_hardware_selection=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
