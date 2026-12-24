"""Screen a fixed first-leg midpoint roster on the short taller-base lateral route."""
from itertools import combinations
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_sequential_tick_stock as prior

SOURCE_SHA = "7efcba0e42deee1044fae2152769fb96bd4fdc9964c2158345b836eff419ee48"
SOURCE_PATH = prior.ENDPOINT_PATH.with_name("embodiment-sequential-tick-stock-v1.json")
ROSTER = (("direct",None,0.),("shoulder_minus",1,-.25),("shoulder_plus",1,.25),
          ("elbow_minus",2,-.25),("elbow_plus",2,.25))
SUBDIVISIONS = 16


def path(start, first, second, joint, offset):
    midpoint = (np.array(start)+first)/2
    if joint is not None:
        midpoint[joint]+=offset
    knots = np.asarray([start,midpoint,first,second])
    # 8 samples per half of the first leg, 16 across the second; include shared knot once.
    return midpoint.tolist(), np.concatenate([
        np.linspace(a,b,n,endpoint=False) for a,b,n in zip(knots[:-1],knots[1:],(8,8,16),strict=True)
    ]+[knots[-1:]]).tolist()


def audit():
    parent=prior.parent
    pinned=parent.dynamics.paired.bundle.pinned
    old=pinned(SOURCE_PATH,SOURCE_SHA)
    replay=pinned(parent.REPLAY_PATH,parent.REPLAY_SHA)
    case,=[c for c in replay["runs"] if c["design"]=="short" and c["route"]==old["route"]]
    arm=parent.stock._changed_forearm_length(parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    if parent.digest(arm.model_dump(mode="json"))!=case["identities"]["plant"] or case["identities"]!=old["identities"]:
        raise ValueError("Wrong arm or policy")
    start=case["rows"][0]["start_q_rad"]
    first,second=[w["ik"]["q_rad"] for w in case["rows"]]
    cad=parent.stock.geometry.cad
    kernel=cad.require_kernel()
    blanks={}
    for link in arm.links:
        s=link.genome.section
        blanks[link.name]=cad.build_solid(link.length_m,s.outer_width_m,s.outer_height_m,s.wall_thickness_m,kernel,link_frame=True)
    adjacent={frozenset((j.parent,j.child)) for j in arm.joints}
    states,candidates={},[]
    for label,joint,offset in ROSTER:
        midpoint,samples=path(start,first,second,joint,offset)
        keys=[]
        for q in samples:
            key=parent.digest([case["identities"]["plant"],q])
            keys.append(key)
            if key in states:
                continue
            valid=arm.within_limits(q,tol=0.)
            pairs=None
            if valid:
                fk=forward_kinematics(arm,q)
                placed={n:cad._place(body,fk.link_transforms[n],kernel) for n,body in blanks.items()}
                pairs=[dict(pair=[a,b],**cad.measure(placed[a],placed[b])) for a,b in combinations(placed,2)
                       if frozenset((a,b)) not in adjacent]
            states[key]=dict(q_rad=q,within_limits=valid,pairs=pairs)
        failed=[i for i,k in enumerate(keys) if not states[k]["within_limits"] or
                any(p["status"]!="positive_gap" for p in states[k]["pairs"])]
        candidates.append(dict(label=label,midpoint_q_rad=midpoint,joint_index=joint,offset_rad=offset,
                               states=keys,failed_indices=failed,passes=not failed))
    return dict(schema="daedalus.sequential_waypoint_detour.v1",replay_sha256=parent.REPLAY_SHA,
                tick_stock_sha256=SOURCE_SHA,identities=case["identities"],route=case["route"],
                policy_requests_sha256=[parent.digest(w["request"]) for w in case["rows"]],
                original_observed_interference_ticks=[r["tick"] for r in old["rows"]
                    if any(p["status"]!="positive_gap" for p in r["pairs"])],
                joint_knots=[start,first,second],subdivisions_per_leg=SUBDIVISIONS,
                states=states,candidates=candidates)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
