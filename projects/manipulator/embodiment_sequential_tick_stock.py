"""Exact hollow-stock distances at 41 recorded short-arm lateral-approach controller states."""
import json
from . import embodiment_sequential_achieved_stock as parent

ENDPOINT_SHA = "c1b4c2d935173abb6373981519fca05c1ad63422e3925b82f64ef837b3952806"
ENDPOINT_PATH = parent.REPLAY_PATH.with_name("embodiment-sequential-achieved-stock-v1.json")


def audit():
    pinned = parent.dynamics.paired.bundle.pinned
    replay = pinned(parent.REPLAY_PATH,parent.REPLAY_SHA)
    ends = pinned(ENDPOINT_PATH,ENDPOINT_SHA)
    case, = [r for r in replay["runs"] if (r["design"],r["route"]) == ("short","lateral_approach")]
    arm = parent.stock._changed_forearm_length(parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    design = parent.digest(arm.model_dump(mode="json"))
    if design != case["identities"]["plant"] or ends["replay_sha256"] != parent.REPLAY_SHA:
        raise ValueError("Design or replay mismatch")
    kernel = parent.stock.geometry.cad.require_kernel()
    rows = []
    for leg,waypoint in enumerate(case["rows"]):
        trace = waypoint["run"]["trace"]
        if not waypoint["run"]["completed"] or len(trace)!=21:
            raise ValueError("Incomplete source leg")
        for index,sample in enumerate(trace):
            source = dict(leg=leg,leg_tick=index,trace_row_sha256=parent.digest(sample))
            q = sample["q_rad"]
            if sample["time_s"]!=index/32:
                raise ValueError("Changed source clock")
            if leg and index==0:
                if q!=rows[-1]["q_rad"] or sample["qd_rad_s"]!=trace_end_velocity:
                    raise ValueError("Boundary state discontinuity")
                rows[-1]["sources"].append(source)
                continue
            state_id = parent.digest([design,q])
            pairs = [p for p in parent.stock.geometry.contacts(arm,q,kernel) if not p["adjacent"]]
            tick = leg*20+index
            if tick in (0,20,40):
                side = "start" if tick==0 else "terminal"
                archived, = [o for o in ends["occurrences"] if o["design"]=="short" and
                             o["route"]==case["route"] and o["waypoint"]==leg and o["side"]==side]
                if archived["state_id"]!=state_id or pairs!=[p for p in ends["states"][state_id]["pairs"] if not p["adjacent"]]:
                    raise ValueError("Endpoint mismatch")
            rows.append(dict(tick=tick,time_s=tick/32,state_id=state_id,q_rad=q,sources=[source],pairs=pairs))
        trace_end_velocity = trace[-1]["qd_rad_s"]
    return dict(schema="daedalus.sequential_tick_stock.v1",route=case["route"],identities=case["identities"],
                replay_sha256=parent.REPLAY_SHA,endpoint_sha256=ENDPOINT_SHA,
                routes_sha256=replay["routes_sha256"],rows=rows)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
