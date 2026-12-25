"""Wall-gauge choice on a predeclared ordered bracket-lug inspection."""
import json
import math
from core.assembly import forward_kinematics
from . import embodiment_rail_sequence as rail
from . import embodiment_rail_axis_adapter as axis
from . import embodiment_clip_gain_transfer as prior
parent = prior.parent

ancestor,source = parent.ancestor,rail.source
SHA = "51466539cb3d2ccdf116c515fd7631cb7ffb93c4efe2ad16d76d07d68727e66b"
GOALS = ([.4421,.1908,.0251],[.4619,.1713,.0268])
ARCHIVE = parent.ARCHIVE.with_name("embodiment-bracket-wall-choice-v1.json")


def audit():
    pin = source.radial.previous.pinned
    clip = pin(prior.ARCHIVE,SHA)
    latch = pin(parent.ARCHIVE,clip["parent_sha256"])
    sealed = pin(ancestor.ARCHIVE,latch["parent_sha256"])
    previous = ancestor.previous
    composition = pin(previous.ARCHIVE,sealed["parent_sha256"])
    order = pin(previous.prior.ARCHIVE,composition["source_sha256"])
    shim = pin(previous.prior.parent.ARCHIVE,order["parent_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    corpus = [clip,latch,sealed,composition,order,shim,*docs.values()]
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
        second = dict(status="blocked",decision=None,ik=None,run=None)
        if boundary is not None:
            decision = decide(boundary,GOALS[1])
            second.update(status="abstained",decision=decision)
            if decision["command_m"] is not None:
                ik = source.radial.bc.solve_position(arm,decision["command_m"],boundary["q_rad"],.0001,[4.]*6,70,2700.)
                second.update(status="ik_failed",ik=ik)
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    run = parent.replay(arm,measure,boundary,ik["retarget_q_rad"],GOALS[1],limits,inertia,inertia)
                    second.update(status="passed" if run["passed"] else "failed",run=run)
        legs = [first,second]
        observed = [leg["run"] for leg in legs if leg["run"] is not None]
        def maximum(key):
            values = [r[key] for r in observed if r[key] is not None]
            return max(values,default=None)
        cases[wall] = dict(design_sha256=ep["design_sha256"],release_sha256=source.digest(release),
                           forearm_mass_kg=source.transfer.wall.properties(arm)["beam"]["mass_kg"],
                           legs=legs,handoff=boundary,observed_legs=len(observed),
                           passes=sum(leg["status"]=="passed" for leg in legs),
                           peak_stress_pa=maximum("stress_pa"),peak_requested_nm=maximum("peak_requested_nm"),
                           peak_displacement_m=maximum("displacement_m"),worst_deadline_error_m=maximum("terminal_error_m"))
    return dict(schema="daedalus.bracket_wall_choice.v1",parent_sha256=SHA,policy_sha256=sealed["model_sha256"],
                family="ordered_bracket_lug_inspection",split="predeclared_authored_evaluation",goals=GOALS,
                task_sha256=source.digest(GOALS),deadlines_s=[.5,1.],first_kp_kd=[36,12],second_kp_kd=[64,16],
                limits=limits,payload_kg=sealed["payload_kg"],drive=sealed["drive"],cases=cases,
                budgets={k:select(cases,m,s) for k,(m,s) in BUDGETS.items()})


BUDGETS = {"mass_limited":(.33,100000.),"stress_limited":(.36,87000.)}


def select(cases,mass_cap_kg,stress_cap_pa):
    if not all(math.isfinite(v) and v>=0 for v in (mass_cap_kg,stress_cap_pa)):
        raise ValueError("Invalid budget")
    reasons,passed = {},[]
    if set(cases)!={"3.5","4.0"}:
        raise ValueError("Incomplete design pair")
    for wall,c in cases.items():
        flags = []
        if len(c["legs"])!=2 or not all(r["status"]=="passed" and r.get("run") and
                                        set(r["run"]["checks"])=={"completed","tracking","unclipped","stock","stress_pa","displacement_m"} and
                                        all(v is True for v in r["run"]["checks"].values()) for r in c["legs"]):
            flags.append("incomplete_or_failed_task")
        for key,cap in (("forearm_mass_kg",mass_cap_kg),("peak_stress_pa",stress_cap_pa)):
            if c[key] is None or not c[key]<=cap:
                flags.append(key)
        reasons[wall] = flags
        if not flags:
            passed.append(wall)
    passed.sort(key=lambda w:(cases[w]["forearm_mass_kg"],w))
    return dict(forearm_mass_limit_kg=mass_cap_kg,stress_limit_pa=stress_cap_pa,rejected_reasons=reasons,
                eligible=passed,selected=passed[0] if passed else None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
