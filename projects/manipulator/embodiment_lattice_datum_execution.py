"""Evaluate two frozen command methods at the sole preregistered lattice recommendation."""
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_fixture_lattice_admission as lattice

io,relay=lattice.io,lattice.relay
CONTROL=("embodiment-fixture-lattice-admission-v1.json","2f88551c4f6f4f6ab762a2d1548d829409ca1e9b8376805e7e90d82f5edfd492")
DATUM_MM=(475,220,20)


def seal(report,starts,hist,train,policy,model):
    p=report["protocol"]
    if (tuple(report["screening"]["recommended_xyz_mm"] or ())!=DATUM_MM or p["plan"]!=lattice.PLAN
            or io.digest(p)!=report["protocol_sha256"] or io.digest(hist)!=p["history_sha256"]
            or io.digest(train)!=p["training_exclusion_sha256"] or model["sha256"]!=io.digest(model["body"])
            or policy["model_sha256"]!=model["body"]["parent_sha256"]):
        raise ValueError("Different preselected target, registration or policy")
    chosen,=[c for c in report["screening"]["cells"] if tuple(c["xyz_mm"])==DATUM_MM]
    verified=lattice.evaluate(dict(lattice.PLAN,origin_mm=DATUM_MM,counts=[1,1,1]),starts,hist,train)["cells"][0]
    if verified!=chosen or not chosen["eligible"] or p["starts"]!=[
            dict(identity=i,tool_m=t,release_sha256=io.digest(s)) for _,t,s,i in starts]:
        raise ValueError("Different geometry or commissioning release")
    goal=[x/1000 for x in DATUM_MM]
    body=dict(sources=dict((CONTROL,lattice.ADAPTER)),lattice_protocol_sha256=report["protocol_sha256"],
              history_sha256=p["history_sha256"],training_exclusion_sha256=p["training_exclusion_sha256"],
              model_sha256=policy["model_sha256"],combined_model_sha256=model["sha256"],
              starts=[dict(identity=i,release_sha256=io.digest(s)) for _,_,s,i in starts],
              selected_goal_m=goal,candidates=[dict(goal_m=goal,eligible=True,geometry=chosen)],
              ticks=64,rates_hz=policy["rates_hz"],caps=policy["caps"],limits=policy["limits"],payload_kg=policy["payload_kg"])
    return dict(body=body,sha256=io.digest(body))


def execute(start,seal,query,model,donor,prep):
    _,tool,state,ident=start
    p=seal["body"]
    source=dict(identity=ident,release_sha256=io.digest(state))
    if source not in p["starts"] or io.digest(p)!=seal["sha256"]:
        raise ValueError("Unregistered start or target")
    base=query(tool,p["selected_goal_m"])
    extended=cap.indicator.previous.infer(model,base,tool,p["selected_goal_m"])
    if extended is not base and extended["command_m"] is not None:
        extended=dict(extended,branch="combined_lesson_linear")
    row=dict(start=source,policies={},executions={})
    for name,decision in (("frozen",base),("combined",extended)):
        cmd=decision["command_m"]
        key=passed=None
        status=decision["status"]
        if cmd is not None:
            key=io.digest(dict(start=source,protocol_sha256=seal["sha256"],command_m=cmd))
            if key not in row["executions"]:
                branch=dict(p,starts=[source])
                witness,=relay.socket.execute(dict(body=branch,sha256=io.digest(branch)),[start],lambda *_:decision,donor,prep)
                row["executions"][key]=witness
            witness=row["executions"][key]
            status=witness["status"]
            passed=witness["assessment"]["passed"]
        row["policies"][name]=dict(action=decision,execution=key,status=status,physical_passed=passed)
    return row


def audit():
    report,adapter=map(io.pinned,(CONTROL,lattice.ADAPTER))
    starts,hist,train,refs=lattice.geometry_inputs()
    if refs!=report["protocol"]["sources"]:
        raise ValueError("Changed evidence bank")
    _,_,query,_,policy,donor,prep=relay.socket.previous.registry()
    model=adapter["model"]
    registration=seal(report,starts,hist,train,policy,model)
    rows=[execute(s,registration,query,model,donor,prep) for s in starts]
    return dict(schema="daedalus.lattice_datum_execution.v1",registration=registration,rows=rows,
                unique_plant_runs=sum(w["run"] is not None for r in rows for w in r["executions"].values()),
                scope="Synthetic point picked by pre-inference geometric admission and shortest worst Cartesian travel "
                      "on a particular lattice. Both methods share each design's development commissioning release. "
                      "This is a conditional novel-datum result, not an independently sampled task distribution.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
