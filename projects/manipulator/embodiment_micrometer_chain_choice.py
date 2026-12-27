"""Minimum observed mass for a conditional micrometer job or its mandatory approach."""
from . import embodiment_two_datum_design_search as prior

io, digest = prior.io, prior.digest
ADAPTED = ("embodiment-route-equivariant-adapter-v1.json","7af55cbe24aa1ec3b8a37244bc789c4f0702c7d29e21a1bc22ecf03841d126bc")
STRIP = ("embodiment-micrometer-strip-transfer-v1.json","1f9b8f59fd0fd283f8ba80b18273437631f9737c675c9b92a4347245ef7031f8")
REVERSE = ("embodiment-lattice-to-high-v1.json","a37f32395d51e6053b85d5000ea7fecdc8236f576d6172d174b1cc6b9761fb06")
FIELDS = ("q_rad","qd_rad_s","reference_q_rad")
CHAIN = ("lattice","high","strip")
CONTEXTS = dict(registered=prior.CAPS,stress_90k=dict(prior.CAPS,stress_pa=90000.),
                stress_91_5k=dict(prior.CAPS,stress_pa=91500.),
                joint_reserve=dict(prior.CAPS,stress_pa=91500.,requested_nm=3.58))


def inspect_motion(w,start,goal):
    run = w["run"]
    a = w["assessment"]
    if not run or w["start"] != start or a["goal_m"] != goal:
        raise ValueError("Witness without registered goal or start")
    trace = run["trace"]
    state = {k:trace[0][k] for k in FIELDS}
    if (digest(state) != start["release_sha256"] or digest(trace) != run["trace_sha256"]
            or a["trace_sha256"] != run["trace_sha256"] or run["ticks"] != 64
            or a["passed"] is True and (run["stop"] is not None or not all(run["checks"].values()) or trace[-1]["tick"] != 64)):
        raise ValueError("Broken trace or achieved handoff")
    m = dict(mass_kg=start["identity"]["mass_kg"],requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],
             tracking_m=trace[-1]["error_m"],deadline_s=run["ticks"]/32)
    if any(a["metrics"][k] != m[k] for k in ("requested_nm","stress_pa","tracking_m")):
        raise ValueError("Inconsistent measured metrics")
    return dict(status="physical_pass" if a["passed"] else "physical_failure",passed=a["passed"],trace=a["trace_sha256"],measured=m),{
        k:trace[-1][k] for k in FIELDS}


def inventory(root=io.choice.ROOT):
    lattice,route,adapt,strip = [io.read(root,r) for r in (prior.SOURCES["lattice"],REVERSE,ADAPTED,STRIP)]
    if any(digest(d["protocol"]) != d["protocol_sha256"] for d in (route,adapt,strip)):
        raise ValueError("Unsealed protocol")
    p = strip["protocol"]
    model = adapt["model"]
    parent,child = p["models"]
    if (digest(model["body"]) != model["sha256"] or model["sha256"] != child or model["body"]["parent_sha256"] != parent
            or p["sources"].get(ADAPTED[0]) != ADAPTED[1] or adapt["protocol"]["sources"].get(REVERSE[0]) != REVERSE[1]
            or (p["ticks"],p["rates_hz"],p["payload_kg"]) != (64,[32,256],.150)):
        raise ValueError("Incompatible models or motion protocol")
    designs = {}
    for wall,ref in prior.RELEASES.items():
        d = io.read(root,ref)
        ident = d["identity"]
        start = dict(identity=ident,release_sha256=digest(d["release"]))
        first, = (r for r in lattice["rows"] if r["start"]==start)
        reverse, = (r for r in route["rows"] if r["start"]==start)
        mid, = (r for r in adapt["route"] if r["start"]["identity"]==ident)
        last, = (r for r in strip["rows"] if r["start"]["identity"]==ident)
        registration = mid["registration"]
        if (any(registration[k] != p[k] or lattice["registration"]["body"][k] != p[k]
                for k in ("rates_hz","payload_kg","ticks","caps","limits"))
                or registration["model_sha256"] != child or registration["combined_model_sha256"] != parent
                or lattice["registration"]["body"]["combined_model_sha256"] != parent):
            raise ValueError("Unmatched design or motion clock")
        lkey = first["policies"]["combined"]["execution"]
        first_cell,state = inspect_motion(first["executions"][lkey],start,route["protocol"]["goals_m"][0])
        if (state != reverse["state"] or not first_cell["passed"] or first_cell["trace"] != mid["predecessor_trace_sha256"]
                or mid["baseline"]["command_m"] is not None or mid["baseline"]["status"] != "abstained"):
            raise ValueError("Wrong lattice handoff or baseline")
        if mid["baseline"] != reverse["successor"]["policies"]["combined"]["action"]:
            raise ValueError("Different baseline abstention")
        high_cell,state = inspect_motion(mid["adapted"],dict(identity=ident,release_sha256=digest(state)),adapt["protocol"]["route_goal_m"])
        if last["start"] != dict(identity=ident,release_sha256=digest(state)) or not high_cell["passed"] or high_cell["trace"] not in p["predecessor_traces"]:
            raise ValueError("Strip is disconnected from high datum")
        chain = {"lattice":first_cell,"high":high_cell}
        baseline = {"lattice":first_cell,"high":dict(status="abstained",trace=None,passed=None,measured=None)}
        for label,cells in (("combined",baseline),("isotropic",chain)):
            decision = last["methods"][label]
            key = digest(dict(start=last["start"],command_m=decision["action"]["command_m"],protocol_sha256=strip["protocol_sha256"]))
            if key != decision["execution"]:
                raise ValueError("Wrong strip command witness")
            witness = last["executions"][key]
            if witness["action"]["command_m"] != decision["action"]["command_m"] or witness["assessment"]["passed"] != decision["physical_passed"]:
                raise ValueError("Strip decision and trace disagree")
            cell,_ = inspect_motion(witness,last["start"],p["selected_goal_m"])
            cells["conditional_strip"] = cell
            cells["strip"] = cell if label=="isotropic" else dict(status="blocked_predecessor",trace=None,passed=None,measured=None)
        designs[wall] = dict(identity=ident,policies={parent:baseline,child:chain})
    return dict(models=dict(combined=parent,isotropic=child),designs=designs)


def audit():
    data = inventory()
    scenarios = {name:{h:{label:prior.choose(data,model,caps,tasks) for label,model in data["models"].items()}
                       for h,tasks in (("from_achieved_high",("conditional_strip",)),("full_chain",CHAIN))}
                 for name,caps in CONTEXTS.items()}
    return dict(schema="daedalus.micrometer_chain_choice.v1",sources=dict((prior.SOURCES["lattice"],REVERSE,ADAPTED,STRIP,*prior.RELEASES.values())),
                evidence=data,scenarios=scenarios,scope="Retrospective synthetic minimum-mass selection. Shared combined-policy "
                "lattice entry for both strategies; isotropic extension used from its endpoint onward. Conditional strip "
                "comparison presupposes the achieved adapted high endpoint. Caps apply per 2-second mark; full chain takes 6 seconds.")


if __name__ == "__main__":
    print(io.choice.encoded(audit()),end="")
