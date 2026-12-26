"""Freeze minimum-mass choices on stepped records before opening the spacer evaluation."""
import json
from . import embodiment_spacer_stepped_design_choice as paired

ARCHIVE=paired.DIRECTORY/"embodiment-stepped-spacer-sealed-choice-v1.json"
TRAIN=("stepped-corrected-transfer","stepped-corrected-route","stepped-datum-frontier-transfer","raised-triangle-loaded")
TEST=("spacer-grid-protocol","saddle-clip-transfer")
STEPPED=paired.REQUIRED[:5]
SPACER=paired.REQUIRED[5:]
GATES={"completed","displacement_m","stock","stress_pa","tracking","unclipped"}
digest=paired.prior.fixture.digest


def freeze():
    transfer,route,original,loaded=(paired.load(name) for name in TRAIN)
    if (transfer["route_sha256"]!=paired.PINS[TRAIN[1]] or transfer["original_fixture_sha256"]!=paired.PINS[TRAIN[2]]
        or route["nominal_approach_sha256"]!=paired.PINS[TRAIN[3]]
        or original["model_sha256"]!=transfer["frozen_policy_sha256"] or original["limits"]!=route["limits"]):
        raise ValueError("Stepped split provenance mismatch")
    candidates={}
    for wall in ("3.9","4.0"):
        thin=wall=="3.9"
        keyed=route["legs"][:2] if thin else loaded["routes"][wall]["approach"]
        state=keyed[0]["start"]
        release_sha=digest(state)
        if release_sha!=(digest(route["release"]) if thin else route["nominal_release_sha256"]):
            raise ValueError("Wrong keyed start")
        rows={}
        for i,leg in enumerate(keyed):
            rows[f"keyed/{i}"],state=paired.observe(leg,state,24,GATES)
        if digest(state)!=(digest(transfer["corrected_handoff"]) if thin else transfer["nominal_handoff_sha256"]):
            raise ValueError("Unexpected stepped handoff")
        for i,xyz in enumerate(original["task"]["datums_mm"]):
            leg=(route["legs"][2] if i==transfer["prior_site"] else transfer["marks"][str(i)]) if thin else original["cases"][wall]["marks"][i]
            if leg["goal_m"]!=[v/1000 for v in xyz]:
                raise ValueError("Wrong stepped goal")
            rows[f"stepped/{i}"],_=paired.observe(leg,state,16,GATES)
        candidates[wall]=dict(rows=rows,release_sha256=release_sha,
                              design_sha256=transfer["actual_design_sha256" if thin else "nominal_design_sha256"],
                              mass_kg=transfer["mass_kg" if thin else "nominal_mass_kg"])
    receipt=dict(schema="stepped_only_receipt.v1",sources={k:paired.PINS[k] for k in TRAIN},
                 payload_kg=route["payload_kg"],policy_sha256=original["model_sha256"],required=STEPPED,
                 limits=route["limits"],commissioning_sha256=route["commissioning_sha256"],candidates=candidates,
                 choices={k:paired.choose(candidates,caps,STEPPED) for k,caps in paired.CONTEXTS.items()})
    return dict(receipt=receipt,sha256=digest(receipt))


def compare(fixed,oracle,candidates):
    best=oracle["choice"]
    status=oracle["scores"][fixed]["status"] if fixed else "abstained"
    if status=="feasible" and best:
        label="feasible"
        regret=candidates[fixed]["mass_kg"]-candidates[best]["mass_kg"]
    else:
        regret=None
        label=("missed_feasible_option" if best else "no_observed_feasible_option") if fixed is None else status
    return dict(frozen_choice=fixed,frozen_spacer_status=status,comparison=label,oracle_choice=best,
                feasible_mass_regret_kg=regret,oracle_scores=oracle["scores"])


def evaluate(seal):
    receipt=seal["receipt"]
    if digest(receipt)!=seal["sha256"] or receipt["sources"]!={k:paired.PINS[k] for k in TRAIN}:
        raise ValueError("Unverified stepped-only decision")
    spacer,saddle=(paired.load(name) for name in TEST)
    if (spacer["corrected_release_sha256"]!=receipt["commissioning_sha256"] or
        spacer["previous_fixture_sha256"]!=receipt["sources"][TRAIN[0]] or
        spacer["model_sha256"]!=receipt["policy_sha256"] or spacer["payload_kg"]!=receipt["payload_kg"] or
        spacer["limits"]!=receipt["limits"] or set(spacer["task_gates"])!=GATES):
        raise ValueError("Unpaired spacer protocol")
    candidates={}
    for wall,source in receipt["candidates"].items():
        out=spacer["outcomes"][wall]
        state=out["release"]
        if digest(state)!=source["release_sha256"] or out["design_sha256"]!=source["design_sha256"]:
            raise ValueError("Design or release changed")
        rows={}
        for i,(leg,xyz) in enumerate(zip(out["legs"],spacer["task"]["goals_mm"],strict=True)):
            if leg["goal_m"]!=[v/1000 for v in xyz]:
                raise ValueError("Wrong ordered spacer goal")
            rows[f"spacer/{i}"],state=paired.observe(leg,state,16,GATES)
        candidates[wall]=dict(mass_kg=source["mass_kg"],rows=rows)
    return dict(sources={k:paired.PINS[k] for k in TEST},required=SPACER,candidates=candidates,
                comparison={k:compare(choice["choice"],paired.choose(candidates,choice["caps"],SPACER),candidates)
                            for k,choice in receipt["choices"].items()},
                unexecuted_pairs=[dict(pair_mm=r["pair_mm"],geometry_eligible=r["eligible"],physical=None)
                                  for r in spacer["roster"] if r["pair_mm"]!=spacer["task"]["goals_mm"]],
                saddle={w:[dict(status=l["status"],physics=None) for l in c["legs"]] for w,c in saddle["outcomes"].items()})


def audit():
    seal=freeze()
    return dict(schema="daedalus.stepped_spacer_sealed_choice.v1",development=seal,evaluation=evaluate(seal))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
