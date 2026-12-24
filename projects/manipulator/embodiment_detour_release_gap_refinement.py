"""Check fixed joint-linear subdivisions of the two tightest archived release-leg intervals."""
import json
import numpy as np
from . import embodiment_detour_hold_release as release

SOURCE_SHA = "200a134d5fd1d64c3c5a53bf15e236e6c931f3b97ffc2f62c6e827431f6d3a97"
SOURCE_PATH = release.HOLD_PATH.with_name("embodiment-detour-hold-release-v1.json")
SUBDIVISIONS = 16


def rank_intervals(rows):
    gaps=[min(p["distance_mm"] for p in s["pairs"]) for s in rows]
    return sorted(range(len(gaps)-1),key=lambda i:(min(gaps[i:i+2]),max(gaps[i:i+2]),i))


def witness(rows):
    row,pair=min(((s,p) for s in rows for p in s["pairs"]),
                 key=lambda v:(v[1]["distance_mm"],v[0]["task_time_s"],tuple(v[1]["pair"])))
    return dict(kind=row["kind"],task_time_s=row["task_time_s"],state_id=row["state_id"],**pair)


def audit():
    replay=release.hold.residual.previous.parent.prior
    source=replay.DYNAMICS.paired.bundle.pinned(SOURCE_PATH,SOURCE_SHA)
    stock=replay.ticks.parent.stock
    digest=replay.ticks.parent.digest
    arm=stock._changed_forearm_length(stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    design=digest(arm.model_dump(mode="json"))
    if not source["new_task_pass"] or design != source["identities"]["plant"]:
        raise ValueError("Unexpected release result or design")
    measured=[]
    for i,(s,c) in enumerate(zip(source["run"]["trace"],source["stock"],strict=True)):
        if c["tick"]!=i or s["time_s"]!=i/32 or c["task_time_s"]!=source["release_task_time_s"]+i/32:
            raise ValueError("Clock mismatch")
        if digest([design,s["q_rad"]])!=c["state_id"] or len(c["pairs"])!=10:
            raise ValueError("Unmatched geometry")
        measured.append(dict(**c,kind="recorded",q_rad=s["q_rad"],trace_row_sha256=digest(s)))
    selected=rank_intervals(measured)[:2]
    kernel=stock.geometry.cad.require_kernel()
    interior=[]
    for i in sorted(selected):
        left,right=measured[i:i+2]
        for j in range(1,SUBDIVISIONS):
            u=j/SUBDIVISIONS
            q=((1-u)*np.array(left["q_rad"])+u*np.array(right["q_rad"])).tolist()
            pairs=[p for p in stock.geometry.contacts(arm,q,kernel) if not p["adjacent"]]
            interior.append(dict(kind="interpolated",left_tick=i,numerator=j,task_time_s=left["task_time_s"]+u/32,
                                 endpoint_state_ids=[left["state_id"],right["state_id"]],q_rad=q,
                                 state_id=digest([design,q]),pairs=pairs))
    return dict(schema="daedalus.detour_release_gap_refinement.v1",source_sha256=SOURCE_SHA,
                identities=source["identities"],route=source["route"],subdivisions=SUBDIVISIONS,
                selected_left_ticks=selected,recorded=measured,interpolated=interior,
                recorded_minimum=witness(measured),interior_minimum=witness(interior),
                combined_minimum=witness(measured+interior))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
