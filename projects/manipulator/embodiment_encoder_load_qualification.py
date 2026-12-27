"""Select paired encoder designs and policies across caller-required stationary loads."""
import json

from . import embodiment_stratified_episode_export as fmt

ATTR = ("embodiment-encoder-payload-attribution-v1.json",
        "508de054aba76ce066958e9f9f899cc2a8df8fcaac4e2d0b68edf1329ef4f4fa")
TARGET = "embodiment-encoder-index-target-v1.json"


def export(root=fmt.ROOT):
    attr = fmt.read(root,*ATTR)
    parents = {name:fmt.read(root,name,sha) for name,sha in attr["sources"].items()}
    src = parents[TARGET]
    plan = src["plan"]
    if fmt.digest(plan)!=attr["plan_sha256"] or attr["goal_m"]!=plan["fixture"]["goal_m"] or attr["caps"]!=plan["caps"]:
        raise ValueError("Different fixture or caps")
    group = fmt.digest([plan["fixture"],src["plan_sha256"]])
    candidates,observations = [],[]
    for i,(a,t) in enumerate(zip(attr["rows"],src["rows"],strict=True)):
        if (any(a[k]!=t[k] for k in ("design","design_sha256","policy","command_m"))
                or a["policy_sha256"]!=plan["policies"][a["policy"]]
                or fmt.digest(t["endpoint"]["q_rad"])!=a["pose_sha256"] or t["run"] is not None):
            raise ValueError("Different policy, design, posture or dynamics evidence")
        cid = fmt.digest([group,a["design_sha256"],a["policy_sha256"],a["pose_sha256"]])
        candidates.append(dict(id=cid,design=a["design"],policy=a["policy"],mass_kg=t["mass_kg"],
                               design_sha256=a["design_sha256"],policy_sha256=a["policy_sha256"],
                               pose_sha256=a["pose_sha256"],donor_start_kind=t["start_kind"],
                               point_error_m=t["endpoint"]["error_m"],command_m=t["command_m"]))
        for j,s in enumerate(a["samples"]):
            grams = round(1000*s["payload_kg"])
            if grams/1000!=s["payload_kg"] or bool(s["eligible"])!=all(s["checks"].values()):
                raise ValueError("Nonintegral load or inconsistent static label")
            observations.append(dict(candidate_id=cid,load_g=grams,source_pointer=f"/rows/{i}/samples/{j}",
                static_checks=s["checks"],holding_torque_nm=s["load"]["torque_nm"],stress_pa=s["load"]["stress_pa"],
                motion_outcome=None,trace_sha256=None))
    if len({c["id"] for c in candidates})!=4 or len({(o["candidate_id"],o["load_g"]) for o in observations})!=16:
        raise ValueError("Missing or repeated matched sample")
    return dict(schema="daedalus.encoder_load_qualification.v1",sources={**dict([ATTR]),**attr["sources"]},
                fixture_group=group,role="reused_development",goal_m=attr["goal_m"],caps=attr["caps"],
                candidates=candidates,observations=observations)


def decide(dataset,required_loads_g,horizon):
    if (horizon not in ("static","motion") or not required_loads_g
            or any(type(g) is not int or g<0 for g in required_loads_g)
            or len(set(required_loads_g))!=len(required_loads_g)):
        raise ValueError("Expected distinct nonnegative gram loads and a registered horizon")
    index = {(o["candidate_id"],o["load_g"]):o for o in dataset["observations"]}
    if len(index)!=len(dataset["observations"]):
        raise ValueError("Ambiguous duplicate observation")
    scores=[]
    for c in dataset["candidates"]:
        failed,unknown = [],[]
        for g in sorted(required_loads_g):
            o = index.get((c["id"],g))
            if o is None:
                unknown.append(dict(load_g=g,reason="unobserved_load"))
                continue
            required = {"position","travel","mass","holding","stress","displacement","nonadjacent_stock"}
            if set(o["static_checks"])!=required or any(type(v) is not bool for v in o["static_checks"].values()):
                unknown.append(dict(load_g=g,reason="incomplete_gate_evidence"))
                continue
            gates = sorted(k for k,v in o["static_checks"].items() if not v)
            if gates:
                failed.append(dict(load_g=g,gates=gates))
            elif horizon=="motion":
                unknown.append(dict(load_g=g,reason="unobserved_motion"))
        status = "ineligible" if failed else "unknown" if unknown else "eligible"
        scores.append(dict(candidate_id=c["id"],design=c["design"],policy=c["policy"],mass_kg=c["mass_kg"],
                           status=status,failed=failed,unknown=unknown))
    best = min((s for s in scores if s["status"]=="eligible"),
               key=lambda s:(s["mass_kg"],s["design"],s["policy"]),default=None)
    return dict(required_loads_g=sorted(required_loads_g),horizon=horizon,candidates=scores,
                selected=best["candidate_id"] if best else None,
                status="selected" if best else "insufficient_evidence" if any(s["status"]=="unknown" for s in scores)
                       else "no_feasible_option")


def report(root=fmt.ROOT):
    dataset=export(root)
    contexts=[([0],"static"),([0],"motion"),([0,100,125,150],"static"),([100,125,150],"motion"),([0,50],"static")]
    return dict(dataset=dataset,dataset_sha256=fmt.digest(dataset),decisions=[decide(dataset,*c) for c in contexts],
                scope="One reused fixed encoder target. Stationary point-load counterfactuals share each design-policy posture. "
                      "The achieved donor release belongs to 150 g on the short arm. No motion or load-specific commissioning is imputed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
