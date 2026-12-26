"""Verify bounded alternative schedules after a frozen budget adapter fails to admit one."""
import hashlib
import json
from . import embodiment_spacer_budget_adapter as frozen

ARCHIVE=frozen.ARCHIVE.with_name("embodiment-spacer-budget-fallback-v1.json")
ADAPTER_ARCHIVE_SHA="b0dc50c712533d88377e6060bcccd389db74b0d1fc381d9adfa3bd48427f3f1f"
MODEL_SHA="86e467994b33250cf379e09eb1e699ab7c42e5dd34ecf030fec2af1e55d4556d"
# Requests include only engineering limits, and are fixed before a score is consulted.
REQUESTS={
    "registered/3.75s":dict(deadline_s=3.75,stress_pa=100000.,requested_nm=4.),
    "stress_reserve/3.50s":dict(deadline_s=3.5,stress_pa=95000.,requested_nm=4.),
    "torque_reserve/3.75s":dict(deadline_s=3.75,stress_pa=100000.,requested_nm=3.7),
    "joint_reserves/3.50s":dict(deadline_s=3.5,stress_pa=95000.,requested_nm=3.7),
}


def load_inputs():
    raw=frozen.ARCHIVE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ADAPTER_ARCHIVE_SHA:
        raise ValueError("Budget adapter archive changed")
    prior=json.loads(raw)
    source=frozen.load()
    if (prior["adapter"]["sha256"]!=MODEL_SHA or prior["source_sha256"]!=frozen.SOURCE_SHA
        or tuple(prior["split"]["test"])!=tuple(REQUESTS)
        or prior["evidence_hashes"]!={k:frozen.digest(v) for k,v in source["options"].items()}):
        raise ValueError("Model, split or bound episode roster changed")
    return prior,source


def route(bundle,caps,ranked,options,hashes):
    if len(ranked)!=4 or set(ranked)!=set(frozen.selector.ROSTER):
        raise ValueError("Expected four unique catalog options")
    prediction=frozen.predict(bundle,caps)
    first=prediction["option"]
    order=([first] if first is not None else [])+[k for k in ranked if k!=first]
    checks=[]
    chosen=None
    for key in order:
        verdict=frozen.gate(dict(option=key),options.get(key),caps,hashes[key])
        checks.append(dict(candidate=key,stage="adapter" if key==first else "fallback",**verdict))
        if verdict["option"] is not None:
            chosen=key
            break
    unknown=[c["candidate"] for c in checks if c["status"] in ("unknown_evidence","unknown")]
    original=checks[0]["option"] if first is not None else None
    return dict(prediction=prediction,original_option=original,option=chosen,
                status="verified" if chosen else "unknown" if unknown else "no_feasible_option",
                unknown=unknown,checks=checks,original_checks=int(first is not None),
                fallback_checks=len(checks)-int(first is not None),total_checks=len(checks))


def score(option,exact,options):
    best=exact["choice"]
    if option is not None and exact["scores"][option]["status"]!="feasible":
        raise ValueError("Admitted an infeasible or unassessed option")
    comparable=option is not None and best is not None
    return dict(matches_oracle=option==best,missed_feasible=option is None and best is not None,
                mass_regret_kg=options[option]["mass_kg"]-options[best]["mass_kg"] if comparable else None,
                time_difference_s=exact["scores"][option]["elapsed_s"]-exact["scores"][best]["elapsed_s"] if comparable else None)


def audit():
    prior,source=load_inputs()
    options=source["options"]
    # For successful fixed-clock episodes duration is fixed by commissioning plus two marks.
    rank=sorted(options,key=lambda k:(options[k]["mass_kg"],options[k]["ticks"],k))
    decisions={k:route(prior["adapter"],caps,rank,options,prior["evidence_hashes"]) for k,caps in REQUESTS.items()}
    seal=frozen.digest(decisions)
    comparison={}
    for name,row in decisions.items():
        exact=frozen.selector.decide(options,REQUESTS[name])
        if (exact!=source["contexts"][name] or row["original_option"]!=prior["evaluation"][name]["admission"]["option"]
            or row["prediction"]!=prior["evaluation"][name]["prediction"]):
            raise ValueError("Independent oracle or original adapter differs")
        comparison[name]=dict(oracle=exact["choice"],original=score(row["original_option"],exact,options),
                              supervisor=score(row["option"],exact,options))
    return dict(schema="daedalus.spacer_budget_fallback.v1",adapter_archive_sha256=ADAPTER_ARCHIVE_SHA,
                source_sha256=frozen.SOURCE_SHA,model_sha256=MODEL_SHA,evidence_hashes=prior["evidence_hashes"],
                split=prior["split"],requests=REQUESTS,rank=rank,per_context_max_checks=4,
                decisions=decisions,decision_seal_sha256=seal,post_decision_comparison=comparison,
                verification_counts=dict(original=sum(r["original_checks"] for r in decisions.values()),
                                         fallback_additional=sum(r["fallback_checks"] for r in decisions.values()),
                                         combined=sum(r["total_checks"] for r in decisions.values()),
                                         exhaustive=len(options)*len(REQUESTS)))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
