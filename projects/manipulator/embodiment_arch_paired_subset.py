"""Source-joined synthetic arch subset. Export or strictly validate a saved projection."""
import argparse
import json
from pathlib import Path

from . import embodiment_arch_fixed_tcp as fixed
from .embodiment_demo import _unique_fields

SOURCES = {
    "wrench": ("embodiment-arch-interior-wrench-v1.json","c21a3957fdbce41f443886718736d4dab452f921a1fcc82b9927c799b8adbbed"),
    "gravity": ("embodiment-arch-base-hold-torque-v1.json","9c8cf0afe34f8db7a39f2105b8f8accdf17b63c662a5a19a90ec88349625cea1"),
    "interpolation": ("embodiment-arch-stock-interiors-v1.json","65fea1b525c4b9395a3ffa18174d7527d68facb0fc6f8f65ef6fe645ea36f66a"),
    "cad": ("embodiment-arch-height-all-pairs-v1.json","a22680f0217daf870e4def260b335de483416b87491f5df935de374a585b6f93"),
    "stock": ("embodiment-arch-route-stock-v1.json","d2b9409a54ceca57695a9d013a46651449a2ef7bdcee123ec5ffc14e93505c93"),
    "motion": ("embodiment-arch-tcp-route-budget-v1.json","18c488887e4306d501be6fc71d18d8c29eb620903d99830eabac63dc081d4fc0"),
    "train": (fixed.bc.TRAIN,fixed.TRAIN_SHA),
    "checkpoint": (fixed.bc.CHECKPOINT,fixed.clone.CHECKPOINT_FILE_SHA),
}
SCHEMA = "daedalus.arch_paired_subset.v1"
digest = fixed.bc._digest


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def unique_insert(table, key, value):
    require(key not in table or table[key] == value,"Contradictory records for a shared identity")
    table[key] = value


def route_keys(row):
    return row["pair_id"], row["mode"]


def build():
    s = {k:fixed.load(*v) for k,v in SOURCES.items()}
    wrench, gravity, mid, cad, old, motion = [s[k] for k in ("wrench","gravity","interpolation","cad","stock","motion")]
    spec = fixed.clone.contract()
    train = s["train"]
    fixed.bc.verify(train)
    require(s["checkpoint"]["train_sha256"] == train["content_sha256"] and
            motion["contract_sha256"] == digest(spec),"Checkpoint or training link differs")
    train_families = sorted({e["task"]["family"] for e in train["episodes"]})
    require(all(e["task"]["split"] == "train" for e in train["episodes"]) and "arch" not in train_families,
            "Training split overlap")
    tasks, routes, designs, poses, records = {}, {}, {}, {}, {}
    registered = {t["task_id"]:t for t in fixed.bc.tasks("held_out")}
    for w,g,m,r in zip(wrench["routes"],gravity["routes"],mid["routes"],motion["rows"],strict=True):
        pair, mode = route_keys(r)
        require(all(route_keys(x) == (pair, mode) for x in (w,g,m)) and
                w["ordered_pose_ids"] == g["ordered_pose_ids"],"Route or pose sequence differs")
        route_id = digest([pair,mode])
        task = r["task"]
        require(task == registered.get(task["task_id"]) and task["split"]=="held_out" and task["family"]=="arch"
                and w["task_id"] == g["task_id"] == task["task_id"],"Task family or split differs")
        unique_insert(tasks,task["task_id"],task)
        baseline = r["design_sha256"]
        candidate = cad["design_sha256_by_parent"][baseline]
        require(baseline == g["baseline_sha256"] and candidate == w["design_sha256"] == g["design_sha256"] == m["design_sha256"]
                and g["controller_contract_sha256"] == motion["contract_sha256"],"Design or controller mismatch")
        require(route_id not in routes,"Duplicate route")
        routes[route_id] = dict(pair_id=pair, mode=mode, task_id=task["task_id"], motion_design_sha256=baseline,
                                sites=[dict(goal_m=t["goal_m"],status=t["status"], updates=len(t["trial"]["updates"]) if t["trial"] else None)
                                       for t in r["sites"]], samples=[], achieved_all=r["achieved_all"], policy_calls=r["policy_calls"],
                                updates=r["updates"])
        seq = [(m["segments"][0]["start"],None,0,0.)]
        for seg in m["segments"]:
            require(seg["start"] == seq[-1][0],"Discontinuous route")
            seq.extend((k,seg["site"],seg["update"],f) for k,f in zip(seg["interior"],mid["fractions"],strict=True))
            seq.append((seg["end"],seg["site"],seg["update"],1.))
        require([a[0] for a in seq] == w["ordered_pose_ids"],"Interpolation links differ")
        for i,(key,site,update,fraction) in enumerate(seq):
            routes[route_id]["samples"].append(dict(pose_id=key, ordinal=i, site=site, update=update, segment_fraction=fraction))
            beam, holding = wrench["poses"][key],gravity["poses"][key]
            interior = 0. < fraction < 1.
            src = mid["interiors"][key] if interior else old["poses"][key]
            q = src["q_rad"]
            kind = "interior" if interior else "recorded"
            require(beam["kind"] == holding["kind"] == kind and digest(q) == beam["q_sha256"] == holding["q_sha256"]
                    and digest([candidate if interior else baseline,q]) == key and beam["source_design_sha256"] == candidate,
                    "State source mismatch")
            unique_insert(poses,key,dict(kind=kind,q_rad=q,q_sha256=digest(q)))
            thin = beam["walls"]["2"]["design_sha256"]
            require(beam["walls"]["4"]["design_sha256"] == candidate and len({thin,baseline,candidate})==3,
                    "Wall variant mismatch")
            for sha,height,wall in ((baseline,cad["baseline_height_mm"],4),(candidate,cad["candidate_height_mm"],4),
                                    (thin,cad["candidate_height_mm"],2)):
                unique_insert(designs,sha,dict(base_height_mm=height, wall_mm=wall,forearm_change_m=r["forearm_change_m"]))
                pairs = None
                if sha != thin and not interior:
                    label = "baseline" if sha == baseline else "candidate"
                    pairs = [dict(pair=p["pair"],**p[label]) for p in cad["poses"][key]]
                elif sha == candidate:
                    pairs = src["pairs"]
                torques = None if sha == thin else holding["baseline_nm" if sha == baseline else "candidate_nm"]
                structural = None if sha == baseline else beam["walls"][str(wall)]
                evidence_id = digest([sha,key])
                record = dict(record_id=evidence_id, design_sha256=sha, pose_id=key, cad_pairs=pairs,
                              gravity_holding_nm=torques,static_forearm=structural)
                if evidence_id not in records:
                    records[evidence_id] = dict(**record, route_ids=[])
                saved = records[evidence_id]
                require(all(saved[k] == v for k,v in record.items()), "Contradictory design-pose projection")
                require(route_id not in saved["route_ids"], "Duplicate route/design/pose")
                saved["route_ids"].append(route_id)
    doc = dict(schema=SCHEMA,sources={k:dict(file=n,file_sha256=h) for k,(n,h) in SOURCES.items()},
               split="held_out", independent_family_count=1, policy_contract=spec, training_families=train_families,
               task_authorship="original synthetic arch family", controller="authored bounded damped Jacobian update",
               policy="checkpoint-derived synthetic behavior clone", geometry="OpenCascade nonadjacent stock pairs",
               mechanics="static model",interpolation="authored joint-linear quarter points",measured_records=0,
               wrench=wrench["wrench"],zero_wrench=wrench["zero_wrench"],gravity_base_m_s2=gravity["gravity_base_m_s2"],
               payload_kg_for_gravity=gravity["payload_kg"],joint_names=gravity["joint_names"],density_kg_m3=gravity["density_kg_m3"],
               tasks=tasks,routes=routes,designs=designs,poses=poses,rows=list(records.values()))
    validate_keys(doc)
    return doc


def validate_keys(doc):
    require(doc["schema"] == SCHEMA and doc["split"] == "held_out" and
            all(t["split"] == doc["split"] and t["family"] not in doc["training_families"] for t in doc["tasks"].values()),
            "Split or schema mismatch")
    keys = set()
    memberships = {rid:{s["pose_id"] for s in route["samples"]} for rid,route in doc["routes"].items()}
    for row in doc["rows"]:
        design, pose = row["design_sha256"], row["pose_id"]
        require((design,pose) not in keys,"Duplicate design/pose")
        keys.add((design,pose))
        require(row["record_id"] == digest([design,pose]) and design in doc["designs"] and pose in doc["poses"],
                "Unresolved or mismatched row identity")
        routes = row["route_ids"]
        require(bool(routes) and len(routes) == len(set(routes)) and all(pose in memberships.get(rid,set()) for rid in routes),
                "Invalid route membership")


def validate(path):
    doc = json.loads(Path(path).read_bytes(),object_pairs_hook=_unique_fields)
    validate_keys(doc)
    require(digest(doc) == digest(build()),"Subset differs from pinned source projection")
    return dict(schema=SCHEMA, rows=len(doc["rows"]), content_sha256=digest(doc))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--validate",type=Path)
    args = cli.parse_args()
    print(json.dumps(validate(args.validate) if args.validate else build(),allow_nan=False,indent=2))
