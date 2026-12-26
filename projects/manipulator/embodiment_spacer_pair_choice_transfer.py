"""Seal a 16-tick design choice on the first 150 g spacer pair before scoring the disjoint pair."""
import hashlib
import json
from . import embodiment_spacer_stepped_design_choice as paired

ARCHIVE=paired.DIRECTORY/"embodiment-spacer-pair-choice-transfer-v1.json"
DEV="spacer-grid-protocol"
EVAL="spacer-disjoint-pair"
MASS="stepped-wall-tolerance"
PINS={DEV:paired.PINS[DEV],EVAL:"f10b4ae93abb1d8c4afc3d5576ff5818d722b300437af719ce7f41f705c3a8b1",
      MASS:"1bc377dfb7d07eaa4e8c5244468ee9ead6bf8390d9db8b384917539de83ff7a2"}
GATES={"completed","displacement_m","stock","stress_pa","tracking","unclipped"}
REQUIRED=("entry","exit")
# Published legacy scenarios, plus the existing 3.70 Nm reserve from the two-load decision.
CAPS={k:dict(zip(("mass_kg","requested_nm","stress_pa"),v),tracking_m=.001)
      for k,v in paired.prior.fixture.SCENARIOS.items()}
CAPS["torque_3_70"]=paired.prior.CONTEXTS["torque_reserve"]
digest=paired.prior.fixture.digest


def load(name):
    raw=(paired.DIRECTORY/f"embodiment-{name}-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("Archive digest mismatch: "+name)
    return json.loads(raw)


def candidates(report,props):
    if (len(report["task"]["goals_mm"])!=2 or report["task"]["ticks_per_mark"]!=16 or
        report["payload_kg"]!=.15 or report["controller_hz"]!=32 or report["plant_hz"]!=256 or
        set(report["task_gates"])!=GATES or set(report["outcomes"])!={"3.9","4.0"}):
        raise ValueError("Expected paired 150 g, two-mark, 16-tick protocol")
    designs={}
    for wall,out in report["outcomes"].items():
        prop=props[wall]
        if (out["design_sha256"]!=prop["geometry_sha256"] or
            digest(out["release"])!=prop.get("release_sha256",digest(out["release"]))):
            raise ValueError("Design or achieved release mismatch")
        state=out["release"]
        rows={}
        for key,xyz,leg in zip(REQUIRED,report["task"]["goals_mm"],out["legs"],strict=True):
            if leg["goal_m"]!=[v/1000 for v in xyz]:
                raise ValueError("Unexpected ordered goal")
            rows[key],state=paired.observe(leg,state,16,GATES)
        designs[wall]=dict(mass_kg=prop["mass_kg"],geometry_sha256=out["design_sha256"],
                           release_sha256=digest(out["release"]),rows=rows,
                           completed_route_s=1.0 if state is not None else None)
    return designs


def freeze():
    report=load(DEV)
    props=load(MASS)["gauges"]["4.0"]["variants"]
    designs=candidates(report,props)
    body=dict(development_sha256=PINS[DEV],mass_source_sha256=PINS[MASS],task=report["task"],
              controller_model_sha256=report["controller_model_sha256"],policy_sha256=report["model_sha256"],
              correction_limit_nm=report["correction_limit_nm"],limits=report["limits"],designs=designs,
              corrected_release_sha256=report["corrected_release_sha256"],nominal_commission_sha256=report["nominal_commission_sha256"],
              choices={k:paired.choose(designs,v,REQUIRED) for k,v in CAPS.items()})
    return dict(body=body,sha256=digest(body))


def evaluate(seal):
    body=seal["body"]
    if digest(body)!=seal["sha256"] or body["development_sha256"]!=PINS[DEV]:
        raise ValueError("Invalid development seal")
    report=load(EVAL)
    if (report["prior_pair_sha256"]!=PINS[DEV] or report["model_sha256"]!=body["policy_sha256"]
        or report["controller_model_sha256"]!=body["controller_model_sha256"] or report["limits"]!=body["limits"]
        or report["correction_limit_nm"]!=body["correction_limit_nm"]
        or any(report[k]!=body[k] for k in ("corrected_release_sha256","nominal_commission_sha256"))
        or set(map(tuple,report["task"]["goals_mm"])) & set(map(tuple,body["task"]["goals_mm"]))):
        raise ValueError("Evaluation identity or disjointness mismatch")
    designs=candidates(report,body["designs"])
    scores={}
    for name,dev in body["choices"].items():
        choice=dev["choice"]
        oracle=paired.choose(designs,dev["caps"],REQUIRED)
        best=oracle["choice"]
        status=oracle["scores"][choice]["status"] if choice else "abstained"
        feasible=status=="feasible" and best is not None
        scores[name]=dict(choice=choice,status=status,oracle=oracle,
                          missed_feasible=best is not None and status!="feasible",
                          mass_regret_kg=designs[choice]["mass_kg"]-designs[best]["mass_kg"] if feasible else None,
                          time_difference_s=designs[choice]["completed_route_s"]-designs[best]["completed_route_s"] if feasible else None)
    return dict(evaluation_sha256=PINS[EVAL],task=report["task"],designs=designs,results=scores,
                remaining_pairs_without_execution=54)


def audit():
    seal=freeze()
    return dict(schema="daedalus.spacer_pair_choice_transfer.v1",development=seal,evaluation=evaluate(seal))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
