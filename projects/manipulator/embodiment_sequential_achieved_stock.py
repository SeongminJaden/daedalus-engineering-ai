"""Measure actual taller-base replay knots and pair them to available original-base knots."""
import json
from . import embodiment_sequential_base_dynamics as dynamics

REPLAY_SHA = "f32a96e7a195d6595dbf79721c290034b929d3aa3f90392240bc02b9b576821c"
REPLAY_PATH = dynamics.REPAIR_PATH.with_name("embodiment-sequential-base-dynamics-v1.json")
stock = dynamics.baseline.stock
digest = dynamics.digest


def audit():
    pinned = dynamics.paired.bundle.pinned
    replay = pinned(REPLAY_PATH,REPLAY_SHA)
    original = pinned(dynamics.repair.STOCK_PATH,dynamics.repair.STOCK_SHA)
    if replay["routes_sha256"] != original["routes_sha256"]:
        raise ValueError("Different routes")
    kernel = stock.geometry.cad.require_kernel()
    states, occurrences = {}, []
    for case in replay["runs"]:
        name = case["design"]
        donor = stock._changed_forearm_length(stock.build_arm(),{"short":-.02,"nominal":0.}[name])
        arm = donor.model_copy(deep=True)
        arm.link("base_column").genome.section.outer_height_m = .15
        design = digest(arm.model_dump(mode="json"))
        if design != case["identities"]["plant"] or digest(donor.model_dump(mode="json")) != case["identities"]["donor"]:
            raise ValueError("CAD design differs from replay")
        for i,row in enumerate(case["rows"]):
            samples = [("terminal",row["end_q_rad"])]
            if i == 0:
                samples.insert(0,("start",row["start_q_rad"]))
            for side,q in samples:
                old, = [o for o in original["occurrences"] if
                        (o["design"],o["route"],o["waypoint"],o["side"]) == (name,case["route"],i,side)]
                if old["source_row_sha256"] != case["baseline"][i]["evidence_sha256"] or old["policy_sha256"]!=case["identities"]["policy"]:
                    raise ValueError("Unmatched baseline waypoint or policy")
                key = None
                if q is not None:
                    tick = 0 if side == "start" else -1
                    if q != row["run"]["trace"][tick]["q_rad"] or not arm.within_limits(q,tol=0.):
                        raise ValueError("Invalid achieved state")
                    key = digest([design,q])
                    if key not in states:
                        states[key] = dict(design_sha256=design,q_rad=q,pairs=stock.geometry.contacts(arm,q,kernel))
                old_key = old["state_id"]
                before = original["states"].get(old_key)
                paired = None
                if before is not None and key is not None:
                    if old_key != digest([case["identities"]["donor"],before["q_rad"]]):
                        raise ValueError("Wrong original state")
                    changes=[]
                    for a,b in zip(before["pairs"],states[key]["pairs"],strict=True):
                        if a["pair"]!=b["pair"] or a["adjacent"]!=b["adjacent"]:
                            raise ValueError("Different stock pair")
                        if a["status"] != b["status"]:
                            changes.append(dict(pair=a["pair"],adjacent=a["adjacent"],original=a["status"],candidate=b["status"]))
                    paired=dict(same_q=q==before["q_rad"],changes=changes,original_pairs_sha256=digest(before["pairs"]))
                occurrences.append(dict(design=name,route=case["route"],waypoint=i,side=side,
                                        policy_sha256=case["identities"]["policy"],source_row_sha256=digest(row),
                                        status=row["status"],state_id=key,original_state_id=old_key,
                                        original_placement=old["placement"],comparison=paired))
    return dict(schema="daedalus.sequential_achieved_stock.v1",replay_sha256=REPLAY_SHA,
                original_stock_sha256=dynamics.repair.STOCK_SHA,states=states,occurrences=occurrences)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
