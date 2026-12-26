"""Export fixed-policy section evidence and reconstruct the choice using only a sealed input partition."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from . import embodiment_section_split_decision as prior

SCHEMA="daedalus.embodiment.equivariant_wall_dataset.v1"
ROOT=prior.DATA_PATH.parent
DECISION="embodiment-equivariant-wall-choice-v1.json"
MODEL="embodiment-shim-equivariant-sequence-v1.json"
REED="embodiment-reed-switch-transfer-v1.json"
PINS={DECISION:"0e887cca6b100d9f16b3e88defafffb5af02f9ab0e5a38ed6b4507d6c55a8f5d",
      MODEL:"634a9ffc8450a2c1198035b2ac1122211a17da8d81cf8c144a9b7699e4e251dd",
      REED:"86498474240cb5eb5a18cfce7e7c92dd0556817f6cb80e3fff7163426ccc9533",
      prior.DATA_PATH.name:prior.DATA_SHA}
INPUT_SHA="b6a8af6ce47918443bcb5d89afb06e557bf78838352387f16bf0653d9d14c26e"
EXPORT_SHA="409f844e14e02919c52074dc6c624711a8938846479bb84208a40ff60a0ceb08"


def pinned(path,expected):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected:
        raise ValueError("Source digest mismatch: "+path.name)
    return json.loads(raw)


def export():
    decision=pinned(ROOT/DECISION,PINS[DECISION])
    ds=pinned(prior.DATA_PATH,prior.DATA_SHA)
    model=pinned(ROOT/MODEL,PINS[MODEL])["model"]
    reed=pinned(ROOT/REED,PINS[REED])
    b=decision["decision"]["body"]
    if (decision["model_file_sha256"]!=PINS[MODEL] or decision["reed_source_sha256"]!=PINS[REED]
        or decision["paired_dataset_sha256"]!=prior.DATA_SHA or prior.digest(b)!=decision["decision"]["sha256"]
        or b["model_sha256"]!=model["sha256"] or prior.digest(model["body"])!=model["sha256"]
        or reed["receipt"]["body"]["policy_sha256"]!=model["sha256"]):
        raise ValueError("Policy or decision lineage mismatch")
    rows={}
    for ep in ds["episodes"]:
        if ep["fixture"]!="manifold":
            continue
        wall=ep["wall_mm"]
        design=ds["designs"][wall]
        match=b["scores"][wall]
        if (design["design_sha256"]!=b["designs"][wall] or match["score"]["episode_id"]!=ep["episode_id"]
            or match["status"]!="exact_trace_match"):
            raise ValueError("Mismatched design or episode")
        marks=[]
        for w,m in zip(match["witnesses"],ep["marks"],strict=True):
            if (not w["identical_command"] or w["decision"]["command_m"]!=m["policy"]["command_m"]
                or w["reusable_trace_sha256"]!=m["trace_sha256"] or w["start_sha256"]!=m["start_sha256"]):
                raise ValueError("Command or state parity mismatch")
            marks.append(dict(index=m["index"],status=m["status"],gates=m["gates"],metrics=m["metrics"],
                              start_sha256=w["start_sha256"],trace_sha256=m["trace_sha256"],
                              command_m=w["decision"]["command_m"]))
        rows[wall]=dict(design_sha256=design["design_sha256"],release_sha256=design["release_sha256"],
                        episode_id=ep["episode_id"],mass_kg=design["forearm_plus_drive_mass_kg"],
                        commissioning=design["commissioning"],marks=marks,
                        source_file=ep["source"],source_file_sha256=ds["sources"][ep["source"]],
                        source_pointer=ep["source_pointer"])
    packet=dict(role="design_selection",family="manifold",original_role=ds["tasks"]["manifold"]["role"],
                task=ds["tasks"]["manifold"],decision_source_sha256=PINS[DECISION],model_sha256=model["sha256"],
                model_file_sha256=PINS[MODEL],payload_kg=ds["payload_kg"],rates_hz=[32,256],caps=b["caps"],
                commissioning_ticks=[64,16],objective=b["objective"],designs=rows)
    transfer=decision["evaluation"]
    if (transfer["decision_sha256"]!=decision["decision"]["sha256"] or transfer["chosen_wall"]!=b["choice"]
        or transfer["cases"]["4.0"] is not None or transfer["cases"]["4.1"]["score"]!=reed["score"]):
        raise ValueError("Missing or inconsistent transfer lineage")
    return dict(schema=SCHEMA,sources=PINS,selection_inputs=packet,selection_inputs_sha256=prior.digest(packet),
                recorded_output=dict(choice=b["choice"],receipt_sha256=decision["decision"]["sha256"],
                                     statuses={w:v["score"]["status"] for w,v in b["scores"].items()}),
                transfer=dict(role="evaluation_only_reused_fixture",task=reed["receipt"]["body"]["task"],
                              goals_mm=reed["receipt"]["body"]["goals_mm"],source_sha256=PINS[REED],
                              release_sha256=reed["receipt"]["body"]["release_sha256"],**transfer),
                spacer_controls=dict(role="unusable_for_exact_trace_reuse",cases=decision["spacer_parity"]))


def choose(packet):
    if prior.digest(packet)!=INPUT_SHA or packet["role"]!="design_selection":
        raise ValueError("Untrusted selection partition")
    rows={}
    caps=packet["caps"]
    for wall,design in packet["designs"].items():
        phases=[*design["commissioning"].values(),*design["marks"]]
        complete=(len(design["marks"])==len(packet["task"]["goals_mm"]) and
                  all(p["status"]=="passed" and p["metrics"] is not None for p in phases))
        if not complete:
            rows[wall]=dict(status="incomplete",metrics=None)
            continue
        metrics=dict(mass_kg=design["mass_kg"],elapsed_s=sum(p["metrics"]["observed_s"] for p in phases),
                     stress_pa=max(p["metrics"]["stress_pa"] for p in phases),
                     requested_nm=max(p["metrics"]["requested_nm"] for p in phases))
        failed=[k for k,v in metrics.items() if not math.isfinite(v) or v>caps[k]]
        rows[wall]=dict(status="ineligible" if failed else "feasible",metrics=metrics,failed=failed)
    choice=min((w for w,r in rows.items() if r["status"]=="feasible"),
               key=lambda w:(rows[w]["metrics"]["stress_pa"],rows[w]["metrics"]["mass_kg"],w),default=None)
    return dict(choice=choice,scores=rows,selection_inputs_sha256=INPUT_SHA)


def consume(path):
    data=pinned(path,EXPORT_SHA)
    receipt=choose(data["selection_inputs"])
    if receipt["choice"]!=data["recorded_output"]["choice"]:
        raise ValueError("Reconstructed decision differs from source")
    return receipt


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consume",type=Path,help="Validate the canonical export and reconstruct its design choice")
    args=parser.parse_args()
    print(prior.encoded(consume(args.consume) if args.consume else export()),end="")
