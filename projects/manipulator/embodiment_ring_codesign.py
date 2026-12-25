"""Sealed development-only wall/gain decision and separate ordered retaining-ring evaluation."""
import json
from core.assembly import forward_kinematics
from . import embodiment_rail_sequence as rail
from . import embodiment_rail_axis_adapter as axis
from . import embodiment_bracket_wall_choice as br

prior,parent,ancestor,source=br.prior,br.parent,br.ancestor,rail.source
SHA="3d06884f7217f3f4e477752807fcd36b8a82e1d33e05c7f05b9e79304bad465c"
ARCHIVE=br.ARCHIVE.with_name("embodiment-ring-codesign-v1.json")
GOALS=([.4592,.1703,.0248],[.4389,.1895,.0256])
WALLS=("3.5","4.0")
GAINS=("baseline","fixed_gain")


def evidence(first,second,mass):
    phases=[first,second]
    observed=[phase["run"] for phase in phases if phase.get("run") is not None]
    flags=[]
    for i,phase in enumerate(phases):
        if phase["status"]!="passed":
            flags.append(f'leg_{i+1}_{phase["status"]}')
        if phase["status"]=="passed" and (not phase.get("run") or set(phase["run"]["checks"])!={"completed","tracking","unclipped","stock","stress_pa","displacement_m"}):
            flags.append(f"leg_{i+1}_incomplete_evidence")
        if phase.get("run"):
            flags.extend(f"leg_{i+1}_{key}" for key,passed in phase["run"]["checks"].items() if passed is not True)
    peak=max((run["stress_pa"] for run in observed),default=None)
    if peak is None or not peak<=87000.:
        flags.append("stress_budget")
    if not mass<=.36:
        flags.append("mass_budget")
    return dict(eligible=not flags,reasons=flags,mass_kg=mass,peak_observed_stress_pa=peak,
                observed_legs=len(observed),passed_marks=sum(p["status"]=="passed" for p in phases),
                trace_sha256=[p["run"]["trace_sha256"] if p.get("run") else None for p in phases])


def development(latch,clip,properties):
    if any(latch[k]!=clip[k] for k in ("limits","kp_kd","policy_sha256","deadlines_s","payload_kg","drive")):
        raise ValueError("Development protocols differ")
    rows={}
    for w in WALLS:
        props=properties["cases"][w]
        for gain in GAINS:
            entries={}
            for name,task in (("latch",latch),("clip",clip)):
                c=task["cases"][w]
                if c["design_sha256"]!=props["design_sha256"] or c["release_sha256"]!=props["release_sha256"]:
                    raise ValueError("Development arm or release mismatch")
                entries[name]=evidence(c["first"],c["second"][gain],props["forearm_mass_kg"])
            rows[w+"/"+gain]=entries
    choices={}
    for name,walls,gains in (("baseline",WALLS[:1],GAINS[:1]),("wall_only",WALLS,GAINS[:1]),
                             ("gain_only",WALLS[:1],GAINS),("joint",WALLS,GAINS)):
        options=[w+"/"+g for w in walls for g in gains if all(e["eligible"] for e in rows[w+"/"+g].values())]
        choices[name]=min(options,key=lambda key:(rows[key]["latch"]["mass_kg"],GAINS.index(key.split("/")[1])),default=None)
    return dict(rows=rows,choices=choices,forearm_mass_limit_kg=.36,stress_limit_pa=87000.,
                development_tasks=[latch["task_sha256"],clip["task_sha256"]])


def audit():
    pin = source.radial.previous.pinned
    bracket = pin(br.ARCHIVE,SHA)
    clip = pin(prior.ARCHIVE,bracket["parent_sha256"])
    latch = pin(parent.ARCHIVE,clip["parent_sha256"])
    selected = development(latch,clip,bracket)
    selection_sha = source.digest(selected)
    sealed = pin(ancestor.ARCHIVE,latch["parent_sha256"])
    previous = ancestor.previous
    composition = pin(previous.ARCHIVE,sealed["parent_sha256"])
    order = pin(previous.prior.ARCHIVE,composition["source_sha256"])
    shim = pin(previous.prior.parent.ARCHIVE,order["parent_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    corpus = [bracket,clip,latch,sealed,composition,order,shim,*docs.values()]
    off = sealed["model"]
    old = docs[axis.ARCHIVE.name]["model"]
    if source.digest(off)!=sealed["model_sha256"] or source.digest(old)!=off["parent_sha256"]:
        raise ValueError("Invalid frozen weights")
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    pair = docs[previous.prior.parent.prior.prior.wall.ARCHIVE.name]
    inertia = pair["rotor_inertia_kg_m2"]
    limits = sealed["limits"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases = {}
    for wall,c in shim["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        ep = shim["episodes"][c["own_commissioned"]["episodes"][0]]
        release = ep["start"]
        if source.digest(release)!=c["own_commissioned"]["start_sha256"] or source.transfer.wall.properties(arm)["design_sha256"]!=ep["design_sha256"]:
            raise ValueError("Invalid release or arm")
        measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        prior_case = latch["cases"][wall]
        if (latch["kp_kd"]!={"baseline":[36,12],"fixed_gain":[64,16]} or latch["limits"]!=limits
                or latch["policy_sha256"]!=sealed["model_sha256"] or prior_case["release_sha256"]!=source.digest(release)):
            raise ValueError("Different controller, policy or release")
        previous_requests = []
        for task in (latch,clip):
            for w,episode in task["cases"].items():
                source_arm = source.transfer.wall.section_arm(donor,(40,80,float(w)))
                for q,goal in ((episode["first"]["run"]["trace"][0]["q_rad"],task["goals"][0]),
                               (episode["second_start"]["q_rad"],task["goals"][1])):
                    previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(source_arm,q).tool_position().tolist()))
        for w,r in bracket["cases"].items():
            arm_w = source.transfer.wall.section_arm(donor,(40,80,float(w)))
            for goal,leg in zip(bracket["goals"],r["legs"],strict=True):
                if leg["run"]:
                    previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(arm_w,leg["run"]["trace"][0]["q_rad"]).tool_position().tolist()))
        bank = axis.edge.exclusions([*corpus,previous_requests])
        def decide(state,goal):
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            axis.edge.reject_overlap(goal,tool,bank)
            d = axis.learned.adapter.infer(radial,earlier,tool,goal)
            for m,branch in ((octant,"octant_linear"),(old,"axis_augmented_linear"),(off,"off_axis_teacher_fit")):
                if d["command_m"] is None:
                    d = axis.learned.infer(d,m,tool,goal)
                    if d["command_m"] is not None:
                        d = dict(d,branch=branch)
            return d
        first = rail.edge.execute(arm,release,GOALS[0],decide(release,GOALS[0]),measure,inertia,limits)
        boundary = previous.prior.handoff(dict(first,start=release))
        mass=source.transfer.wall.properties(arm)["beam"]["mass_kg"]
        if mass!=bracket["cases"][wall]["forearm_mass_kg"]:
            raise ValueError("Different evaluation mass")
        seconds={g:dict(status="blocked",run=None) for g in GAINS}
        decision=ik=None
        if boundary is not None:
            decision=decide(boundary,GOALS[1])
            base=rail.edge.execute(arm,boundary,GOALS[1],decision,measure,inertia,limits)
            ik=base["ik"]
            seconds["baseline"]=dict(status=base["status"],run=base["run"])
            if base["run"] is not None:
                run=parent.replay(arm,measure,boundary,ik["retarget_q_rad"],GOALS[1],limits,inertia,inertia)
                seconds["fixed_gain"]=dict(status="passed" if run["passed"] else "failed",run=run)
            else:
                seconds["fixed_gain"]=dict(seconds["baseline"])
        cases[wall]=dict(first=first,handoff=boundary,second_decision=decision,second_ik=ik,second=seconds,
                         design_sha256=ep["design_sha256"],release_sha256=source.digest(release),
                         results={g:evidence(first,seconds[g],mass) for g in GAINS})
    outcomes={}
    for mode,choice in selected["choices"].items():
        outcomes[mode]=None
        if choice:
            w,g=choice.split("/")
            outcomes[mode]=dict(candidate=choice,evidence=cases[w]["results"][g])
    return dict(schema="daedalus.ring_codesign.v1",parent_sha256=SHA,development=selected,development_sha256=selection_sha,
                evaluation_family="ordered_retaining_ring_witnesses",task_sha256=source.digest(GOALS),goals=GOALS,
                evaluation_split="predeclared_authored_evaluation",deadlines_s=[.5,1.],policy_sha256=sealed["model_sha256"],
                limits=limits,kp_kd=latch["kp_kd"],cases=cases,frozen_selection_outcomes=outcomes)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
