"""Versioned, simulator-free design inputs and outcomes for the 150 g indicator task."""
import argparse
import hashlib
import json
from . import embodiment_indicator_tolerance_choice as choice

SOURCE = ("embodiment-indicator-tolerance-choice-v1.json","7676026073b5b750dcf5d8b24bc522718b318074ad7ba64b1ebaf1942939f3c8")
SCHEMA = "daedalus_embodiment.indicator_wall_samples.v1"
SPLIT = "synthetic_reused_task_evaluation"
SAMPLES = (("3.60","0"),("3.60","-10"),("3.60","10"),("3.66","0"),("3.66","-10"),("3.66","10"))
METRICS = ("mass_kg","requested_nm","stress_pa","tracking_m","task_s","total_s")


def replay(rows, deadline_s, coverage, caps):
    records = {}
    seen = set()
    for row in rows:
        x,y = row["design_input"],row["outcome"]
        key = (x["nominal_wall_mm"],str(x["wall_offset_um"]))
        if key in seen or key not in SAMPLES:
            raise ValueError("Duplicate or unregistered wall sample")
        seen.add(key)
        if row["status"]=="unknown_missing_sample":
            if y is not None or row["execution_source"] is not None:
                raise ValueError("Invented physical evidence")
            continue
        if row["status"]!="observed" or y is None:
            raise ValueError("Unrecognized sample status")
        records.setdefault(key[0],{})[key[1]]=dict(y["metrics"],original_gates=y["original_gates"],trace_sha256=y["trace_sha256"])
    if seen!=set(SAMPLES):
        raise ValueError("Missing required design-input row")
    return choice.choose(records,deadline_s,coverage,caps)


def export(deadline_s,coverage,caps,root=choice.ROOT):
    raw=(root/SOURCE[0]).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE[1]:
        raise ValueError("Changed decision archive")
    archive=json.loads(raw)
    if archive["records"]!=choice.inventory(root) or archive["sources"]!=choice.PINS or choice.digest(archive["decision"])!=archive["decision_sha256"]:
        raise ValueError("Evidence does not reproduce registered decision lineage")
    data=choice.sources(root)
    heavy,mid,lower,timing=choice.PINS
    per_sample={("3.66","0"):heavy,("3.60","0"):mid,("3.60","-10"):lower}
    origin=data[heavy]["phases"]["movement"]["run"]["trace"][0]
    reset={k:origin[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    task=dict(family="reversing_dog_indicator_plate",goal_m=archive["task_goal_m"],payload_kg=archive["payload_kg"],
              initial_state_sha256=choice.digest(reset),policy_sha256=archive["policy_sha256"],rates_hz=[32,256],
              commissioning_ticks=[64,16],split=SPLIT)
    if task["policy_sha256"]!=data[timing]["receipt"]["model_sha256"]:
        raise ValueError("Policy mismatch")
    group_id=choice.digest([SCHEMA,task])
    rows=[]
    for section,offset in SAMPLES:
        inputs=dict(nominal_wall_mm=section,wall_offset_um=int(offset),nominal_identity=archive["records"][section]["0"]["identity"],
                    task_group=group_id,task_ticks=48 if section=="3.66" else 64)
        sample=archive["records"][section].get(offset)
        fname=per_sample.get((section,offset))
        outcome=execution=None
        if sample is not None:
            doc=data[fname]
            first=doc["phases"]["movement"]["run"]["trace"][0]
            if any(first[k]!=v for k,v in reset.items()):
                raise ValueError("Unpaired initial configuration")
            action=(doc["task"] if fname==heavy else doc["result"])
            execution=dict(archive=fname,sha256=choice.PINS[fname])
            outcome=dict(actual_identity=sample["identity"],release_sha256=sample["release_sha256"],
                         trace_sha256=sample["trace_sha256"],metrics={k:sample[k] for k in METRICS},
                         original_gates=sample["original_gates"],baseline_request=action["baseline"]["status"],
                         adapted_request=action["action"]["status"],adapted_branch=action["action"]["branch"])
        rows.append(dict(id=choice.digest([SCHEMA,inputs]),split=SPLIT,design_input=inputs,execution_source=execution,
                         status="observed" if sample is not None else "unknown_missing_sample",outcome=outcome))
    original=archive["decision"]
    registered=replay(rows,original["task_deadline_s"],original["coverage"],original["caps"])
    if choice.digest(registered)!=archive["decision_sha256"]:
        raise ValueError("Export cannot reconstruct original choice")
    decision=replay(rows,deadline_s,coverage,caps)
    return dict(schema=SCHEMA,sources=dict([SOURCE,*choice.PINS.items()]),task=task,group_id=group_id,
                split_policy="Keep all variants, missing samples and budget contexts in one evaluation group. No training split.",
                trace_order=["commissioning_movement","commissioning_hold","indicator_task"],
                metric_scope="Torque and stress peaks cover all three phases; tracking error and task duration cover the indicator motion.",
                rows=rows,rows_sha256=choice.digest(rows),registered_decision_sha256=archive["decision_sha256"],
                decision=decision,decision_sha256=choice.digest(decision))


def validate(dataset,root=choice.ROOT):
    if dataset.get("schema")!=SCHEMA or choice.digest(dataset["rows"])!=dataset["rows_sha256"]:
        raise ValueError("Invalid dataset or altered rows")
    d=dataset["decision"]
    expected=export(d["task_deadline_s"],d["coverage"],d["caps"],root)
    if choice.digest(dataset)!=choice.digest(expected):
        raise ValueError("Dataset differs from authenticated evidence or split")
    return True


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--deadline-s",required=True,type=float)
    parser.add_argument("--coverage",choices=choice.COVERAGE,required=True)
    for k,v in choice.CAPS.items():
        parser.add_argument("--"+k.replace("_","-"),dest=k,type=float,default=v)
    args=vars(parser.parse_args())
    deadline=args.pop("deadline_s")
    coverage=args.pop("coverage")
    print(choice.encoded(export(deadline,coverage,args)),end="")
