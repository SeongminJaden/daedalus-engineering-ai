"""Choose a wall on exact-command manifold trajectories, then score the frozen choice on reed-switch."""
from . import embodiment_shim_equivariant_sequence as policy
from . import embodiment_section_split_decision as prior

MODEL_SHA="634a9ffc8450a2c1198035b2ac1122211a17da8d81cf8c144a9b7699e4e251dd"
REED_SHA="86498474240cb5eb5a18cfce7e7c92dd0556817f6cb80e3fff7163426ccc9533"
DIRECTORY=prior.DATA_PATH.parent


def evidence(row,design,source,model,goals):
    if row["marks"] is None:
        return dict(status="missing",score=None,witnesses=[])
    legs=source
    for key in row["source_pointer"].strip("/").split("/"):
        legs=legs[key]
    start=design["release_sha256"]
    witnesses=[]
    for mark,leg,xyz in zip(row["marks"],legs,goals,strict=True):
        if leg["goal_m"]!=[v/1000 for v in xyz]:
            raise ValueError("Changed ordered target")
        if leg["status"]=="blocked" and leg["start"] is None and leg["run"] is None:
            return dict(status="blocked",score=None,witnesses=witnesses)
        if prior.digest(leg["start"])!=start:
            raise ValueError("Changed start or ordered target")
        if leg.get("reason") or not leg.get("request"):
            return dict(status="excluded_or_blocked",score=None,witnesses=witnesses)
        req=leg["request"]
        if req!=mark["request"] or mark["policy"]!=leg["policy"] or req["goal_xyz"]!=leg["goal_m"]:
            raise ValueError("Policy request differs from paired dataset")
        action=policy.infer(model,req["tool_xyz"],req["goal_xyz"])
        same=action["command_m"] is not None and action["command_m"]==leg["policy"]["command_m"]
        proof=dict(index=mark["index"],start_sha256=start,decision=action,identical_command=same,
                   donor_command_m=leg["policy"]["command_m"],reusable_trace_sha256=None)
        witnesses.append(proof)
        if not same:
            return dict(status="abstained" if action["command_m"] is None else "command_mismatch",score=None,witnesses=witnesses)
        run=leg["run"]
        if run is None:
            return dict(status="unassessed_"+leg["status"],score=None,witnesses=witnesses)
        if (run["ticks"]!=16 or run["trace_sha256"]!=prior.digest(run["trace"])
                or run["trace_sha256"]!=mark["trace_sha256"]):
            raise ValueError("Missing or changed 16-tick trace")
        if run["stock_sha256"]!=mark["stock_sha256"] or leg["gates"]!=mark["gates"]:
            raise ValueError("Stock or physical gates differ")
        state=lambda r:{k:r[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
        if state(run["trace"][0])!=leg["start"]:
            raise ValueError("Control trace does not start at policy query state")
        start=prior.digest(state(run["trace"][-1]))
        proof["reusable_trace_sha256"]=run["trace_sha256"]
    return dict(status="exact_trace_match",score=prior.assess(row,design,prior.BASE),witnesses=witnesses)


def freeze(rows,designs,sources,model,goals):
    if len(rows)!=2 or {r["wall_mm"] for r in rows}!=set(prior.WALLS) or any(r["fixture"]!="manifold" for r in rows):
        raise ValueError("Manifold candidate roster required")
    scores={r["wall_mm"]:evidence(r,designs[r["wall_mm"]],sources[r["source"]],model,goals) for r in rows}
    eligible={w:s["score"] for w,s in scores.items() if s["status"]=="exact_trace_match"}
    body=dict(source_role="retrospective_transfer repurposed as development",fixture="manifold",caps=prior.BASE,
              objective=["min_peak_stress_pa","min_mass_kg","wall_id"],designs={w:designs[w]["design_sha256"] for w in designs},
              model_sha256=model["sha256"],source_content_sha256={r["source"]:prior.digest(sources[r["source"]]) for r in rows},
              scores=scores,choice=prior.best(eligible))
    return dict(body=body,sha256=prior.digest(body))


def transfer(receipt,reed):
    body=receipt["body"]
    src=reed["receipt"]["body"]
    if (prior.digest(body)!=receipt["sha256"] or prior.digest(src)!=reed["receipt"]["sha256"]
            or src["policy_sha256"]!=body["model_sha256"] or src["design_sha256"]!=body["designs"]["4.1"]
            or src["selection_caps"]!=dict(requested_nm=body["caps"]["requested_nm"],stress_pa=body["caps"]["stress_pa"],deadline_s=body["caps"]["elapsed_s"])
            or src["mass_limit_kg"]!=body["caps"]["mass_kg"]):
        raise ValueError("Transfer design, policy or budget mismatch")
    choice=body["choice"]
    return dict(fixture="reed_switch_bracket_datums",previously_observed=True,decision_sha256=receipt["sha256"],
                chosen_wall=choice,chosen_status=reed["score"]["status"] if choice=="4.1" else "missing" if choice else "abstained",
                cases={"4.0":None,"4.1":dict(score=reed["score"],mass_kg=reed["mass_kg"],legs=[
                    dict(status=l["status"],reason=l.get("reason"),trace_sha256=l["run"]["trace_sha256"] if l["run"] else None)
                    for l in reed["legs"]])},required_marks=2)


def audit():
    m=policy.old.pinned(DIRECTORY/"embodiment-shim-equivariant-sequence-v1.json",MODEL_SHA)["model"]
    data=prior.inputs(prior.DATA_PATH)
    rows=[r for r in data["episodes"] if r["fixture"]=="manifold"]
    sources={r["source"]:policy.old.pinned(DIRECTORY/r["source"],data["sources"][r["source"]]) for r in rows}
    receipt=freeze(rows,data["designs"],sources,m,data["tasks"]["manifold"]["goals_mm"])
    reed=policy.old.pinned(DIRECTORY/"embodiment-reed-switch-transfer-v1.json",REED_SHA)
    spacer={}
    for r in data["episodes"]:
        if r["fixture"]=="spacer":
            doc=policy.old.pinned(DIRECTORY/r["source"],data["sources"][r["source"]])
            spacer[r["wall_mm"]]=evidence(r,data["designs"][r["wall_mm"]],doc,m,data["tasks"]["spacer"]["goals_mm"])
    return dict(schema="daedalus.equivariant_wall_choice.v1",paired_dataset_sha256=prior.DATA_SHA,model_file_sha256=MODEL_SHA,
                reed_source_sha256=REED_SHA,decision=receipt,evaluation=transfer(receipt,reed),spacer_parity=spacer)


if __name__=="__main__":
    print(prior.encoded(audit()),end="")
