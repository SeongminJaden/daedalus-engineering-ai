"""Two geometry-selected standoff strata, jointly sealed before paired policy evaluation."""
from . import embodiment_lattice_datum_execution as previous

io,lattice,relay=previous.io,previous.lattice,previous.relay
CONTROL=("embodiment-lattice-datum-execution-v1.json","5c1331c25f7676509920c20d939567c396b50f4bc3185349330e19c7fd9ff051")
HEIGHTS=(45,95)


def prepare():
    admission,old,adapter=map(io.pinned,(previous.CONTROL,CONTROL,lattice.ADAPTER))
    starts,hist,train,refs=lattice.geometry_inputs()
    _,_,query,_,policy,donor,prep=relay.socket.previous.registry()
    model=adapter["model"]
    old_seal=previous.seal(admission,starts,hist,train,policy,model)
    if io.digest(old_seal)!=io.digest(old["registration"]) or refs!=admission["protocol"]["sources"]:
        raise ValueError("Different archived release, goal or exclusion bank")
    goal=old_seal["body"]["selected_goal_m"]
    hist=relay.cap.parent.gate.prior.rack.ferrule.append_history(hist,[dict(goal_m=goal,tool_m=t) for _,t,_,_ in starts])
    screens={}
    for height in HEIGHTS:
        plan=dict(lattice.PLAN,origin_mm=[*lattice.PLAN["origin_mm"][:2],height],counts=[*lattice.PLAN["counts"][:2],1])
        screens[str(height)]=lattice.evaluate(plan,starts,hist,train)
    body=dict(sources=dict((previous.CONTROL,CONTROL,lattice.ADAPTER)),model_sha256=policy["model_sha256"],
              combined_model_sha256=model["sha256"],strategy="Minimum worst Cartesian displacement in each height plane; XYZ tie-break.",
              standoff_mm=HEIGHTS,history_sha256=io.digest(hist),training_exclusion_sha256=io.digest(train),
              starts=old_seal["body"]["starts"],rates_hz=policy["rates_hz"],ticks=64,payload_kg=policy["payload_kg"],
              caps=policy["caps"],limits=policy["limits"],screens=screens)
    return dict(body=body,sha256=io.digest(body)),starts,query,model,donor,prep


def evaluate(seal,starts,query,model,donor,prep):
    p=seal["body"]
    if io.digest(p)!=seal["sha256"] or p["combined_model_sha256"]!=model["sha256"] or tuple(p["standoff_mm"])!=HEIGHTS:
        raise ValueError("Changed paired registration")
    cases={}
    for height in HEIGHTS:
        screen=p["screens"][str(height)]
        mm=screen["recommended_xyz_mm"]
        if mm is None:
            cases[str(height)]=dict(status="no_eligible_site",rows=[],design_count=len(starts))
            continue
        goal=[v/1000 for v in mm]
        protocol={k:p[k] for k in ("starts","rates_hz","ticks","payload_kg","caps","limits","model_sha256","combined_model_sha256")}
        protocol.update(paired_registration_sha256=seal["sha256"],selected_goal_m=goal,candidates=[dict(goal_m=goal,eligible=True)])
        registration=dict(body=protocol,sha256=io.digest(protocol))
        rows=[previous.execute(s,registration,query,model,donor,prep) for s in starts]
        cases[str(height)]=dict(status="evaluated",registration=registration,rows=rows,design_count=len(starts))
    unique=sum(w["run"] is not None for case in cases.values() for row in case["rows"] for w in row["executions"].values())
    return dict(schema="daedalus.stratified_lattice_transfer.v1",registration=seal,cases=cases,unique_plant_runs=unique,
                scope="Exploratory standoff stratification of the previously screened lattice. The fixed heights and two "
                      "geometry-selected datums precede inference; both methods share the development commissioning releases. "
                      "No fitting, replacement, reset transfer or population inference.")


def audit():
    return evaluate(*prepare())


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
