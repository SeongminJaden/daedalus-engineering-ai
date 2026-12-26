"""Fit a budget-conditioned design/schedule lookup and gate its predictions on archived episodes."""
import hashlib
import json
import math

from . import embodiment_spacer_payload_timing_choice as selector

SOURCE_SHA="15c3a3df4362f1c53f20fe9f4bc716e048c11f9bb35a7f559001ed684d80e5e6"
ARCHIVE=selector.ARCHIVE.with_name("embodiment-spacer-budget-adapter-v1.json")
TRAIN=("registered/3.50s","stress_reserve/3.75s","torque_reserve/3.50s","joint_reserves/3.75s")
TEST=("registered/3.75s","stress_reserve/3.50s","torque_reserve/3.75s","joint_reserves/3.50s")
FEATURES=("deadline_s","stress_pa","requested_nm")
digest=selector.prior.fixture.digest


def load():
    raw=selector.ARCHIVE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError("Unverified source archive")
    return json.loads(raw)


def training_rows(source):
    return [dict(id=k,caps=source["contexts"][k]["caps"],label=source["contexts"][k]["choice"]) for k in TRAIN]


def fit(rows):
    if tuple(r["id"] for r in rows)!=TRAIN or set(TRAIN)&set(TEST):
        raise ValueError("Unexpected training split")
    for row in rows:
        if set(row)!={"id","caps","label"} or set(row["caps"])!=set(FEATURES):
            raise ValueError("Unexpected training fields")
        if not all(math.isfinite(x) for x in row["caps"].values()) or row["label"] not in (*selector.ROSTER,None):
            raise ValueError("Invalid training feature or label")
    spans={k:max(r["caps"][k] for r in rows)-min(r["caps"][k] for r in rows) for k in FEATURES}
    if min(spans.values())<=0 or len({tuple(r["caps"][k] for k in FEATURES) for r in rows})!=len(rows):
        raise ValueError("Degenerate or repeated training contexts")
    body=dict(schema="budget_nearest_neighbor.v1",features=FEATURES,spans=spans,rows=rows,
              metric="squared range-normalized Euclidean distance",tie_rule="earliest training row",
              source_sha256=SOURCE_SHA,training_sha256=digest(rows))
    return dict(model=body,sha256=digest(body))


def predict(bundle,caps):
    model=bundle["model"]
    if digest(model)!=bundle["sha256"] or digest(model["rows"])!=model["training_sha256"]:
        raise ValueError("Changed fitted adapter")
    if set(caps)!=set(FEATURES) or not all(math.isfinite(x) for x in caps.values()):
        raise ValueError("Invalid budget request")
    rows=model["rows"]
    if any(not min(r["caps"][k] for r in rows)<=caps[k]<=max(r["caps"][k] for r in rows) for k in FEATURES):
        return dict(option=None,reason="outside_training_range",neighbors=[])
    distances=[sum(((caps[k]-r["caps"][k])/model["spans"][k])**2 for k in FEATURES) for r in rows]
    nearest=[r for r,d in zip(rows,distances) if math.isclose(d,min(distances),rel_tol=0,abs_tol=1e-12)]
    option=nearest[0]["label"]
    return dict(option=option,reason="learned_abstention" if option is None else "neighbor_label",
                neighbors=[r["id"] for r in nearest],distance_squared=min(distances))


def gate(prediction,option,caps,expected_hash):
    key=prediction["option"]
    if key is None:
        return dict(option=None,status=prediction["reason"],verification=None)
    if option is None:
        return dict(option=None,status="unknown_evidence",verification=None)
    if digest(option)!=expected_hash:
        raise ValueError("Physical evidence integrity mismatch")
    if key!=f"{option['wall_mm']:.1f}/{option['ticks']}":
        raise ValueError("Physical evidence identity mismatch")
    score=selector.decide({key:option},caps)["scores"][key]
    return dict(option=key if score["status"]=="feasible" else None,status=score["status"],verification=score)


def audit():
    source=load()
    bundle=fit(training_rows(source))
    if set(source["contexts"])!=set(TRAIN+TEST):
        raise ValueError("Split does not cover archived context roster")
    options=source["options"]
    hashes={k:digest(v) for k,v in options.items()}
    rows={}
    for name in TEST:
        caps=source["contexts"][name]["caps"]
        if any(row["caps"]==caps for row in bundle["model"]["rows"]):
            raise ValueError("Evaluation budget duplicated in training")
        prediction=predict(bundle,caps)
        k=prediction["option"]
        admitted=gate(prediction,options.get(k),caps,hashes.get(k))
        exact=selector.decide(options,caps)
        if exact!=source["contexts"][name]:
            raise ValueError("Exact selector parity failure")
        oracle=exact["choice"]
        picked=admitted["option"]
        mass_delta=time_delta=None
        if picked is not None and oracle is not None:
            mass_delta=options[picked]["mass_kg"]-options[oracle]["mass_kg"]
            time_delta=exact["scores"][picked]["elapsed_s"]-exact["scores"][oracle]["elapsed_s"]
        rows[name]=dict(caps=caps,prediction=prediction,admission=admitted,oracle=oracle,
                        oracle_status=exact["status"],match=picked==oracle,missed_feasible=picked is None and oracle is not None,
                        mass_regret_kg=mass_delta,time_difference_s=time_delta)
    return dict(schema="daedalus.spacer_budget_adapter.v1",source_sha256=SOURCE_SHA,split=dict(train=TRAIN,test=TEST),
                adapter=bundle,evaluation=rows,evidence_hashes=hashes,goals_mm=source["goals_mm"],
                frozen_motion_policy_sha256=source["policy_sha256"],payload_kg=source["payload_kg"])


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
