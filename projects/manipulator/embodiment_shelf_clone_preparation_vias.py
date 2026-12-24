"""Try the three recorded phase-end postures as geometric preparation waypoints."""
import json

import numpy as np
from . import embodiment_shelf_clone_preparation as parent

SOURCE_SHA = "81d578b2d7135826622673e342ab717df9d29139359785b72b15a1102489db6f"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-shelf-clone-preparation-vias-v1.json")
PHASES = ("first","hold","second")


def audit():
    seq = parent.roster.prior.sequence
    pin = parent.roster.prior.first.source.prior.bundle.pinned
    ref = pin(parent.ARCHIVE,SOURCE_SHA)
    gravity = pin(parent.GRAVITY,parent.GRAVITY_SHA)
    source = seq.sites.short.gravity
    trace = pin(source.SOURCE,source.SHA)
    arm = seq.loaded.assembly()
    design = seq.loaded.digest(arm.model_dump(mode="json"))
    if (design != ref["design_sha256"] or design != trace["design_sha256"] or design != gravity["design_sha256"]
            or tuple(s["stage"] for s in trace["stages"]) != PHASES or gravity["source_sha256"] != source.SHA
            or ref["sources"][parent.GRAVITY.name]!=parent.GRAVITY_SHA or ref["intervals"]!=32
            or trace["payload_kg"]!=ref["payload_kg"] or ref["all_samples_pass"]):
        raise ValueError("Mismatched geometry, baseline, load or archived phase roster")
    measure = seq.sites.short.schedule.stock_evaluator(arm)
    section = seq.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    cache = {}
    def sample(q):
        key = tuple(q)
        if key not in cache:
            pairs = measure(dict(tick=0,q_rad=list(q)))["pairs"]
            load = source.static_at(arm,section,elbow,np.asarray(q),ref["payload_kg"])
            flags = parent.checks(arm,q,load,pairs,ref["limits"])
            cache[key] = dict(q_sha256=seq.loaded.digest([design,list(q)]),load=load,stock_sha256=seq.loaded.digest(pairs),
                              min_gap_mm=min(p["distance_mm"] for p in pairs),checks=flags,
                              failed_pairs=[p for p in pairs if p["status"]!="positive_gap"])
        return cache[key]
    start,end = [np.array(r["q_rad"]) for r in (ref["rows"][0],ref["rows"][-1])]
    for q,base in zip((start,end),(ref["rows"][0],ref["rows"][-1])):
        s = sample(q)
        if s["load"]!=base["load"] or s["stock_sha256"]!=base["stock_sha256"]:
            raise ValueError("Original endpoint parity failed")
    candidates=[]
    for phase in trace["stages"]:
        state=phase["run"]["trace"][-1]
        name=phase["stage"]
        g,=[r for r in gravity["rows"] if [name,state["tick"]] in r["source_rows"]]
        via=np.array(state["q_rad"])
        sampled=sample(via)
        if (g["q_rad"]!=state["q_rad"] or sampled["load"]!=g["loaded"] or sampled["q_sha256"]!=g["pose_sha256"]
                or sampled["stock_sha256"]!=seq.loaded.digest(phase["stock"][-1]["pairs"])):
            raise ValueError("Archived intermediate load, pose or CAD differs")
        segments=[]
        for a,b in ((start,via),(via,end)):
            rows=[]
            for i in range(33):
                f=i/32
                s=sample((1-f)*a+f*b)
                rows.append(dict(index=i,pose_sha256=s["q_sha256"],stock_sha256=s["stock_sha256"],
                                 gap_mm=s["min_gap_mm"],peak_holding_nm=s["load"]["torque_nm"],
                                 stress_pa=s["load"]["stress_pa"],displacement_m=s["load"]["displacement_m"],
                                 failed=[k for k,v in s["checks"].items() if not v],failed_pairs=s["failed_pairs"]))
            segments.append(rows)
        # The via state is recorded at the end and start of the two segments.
        distinct=segments[0]+segments[1][1:]
        failures=[r for r in distinct if r["failed"]]
        candidates.append(dict(phase=name,tick=g["tick"],via_rad=state["q_rad"],recorded_velocity_rad_s=state["qd_rad_s"],
                               via_sha256=g["pose_sha256"],segments=segments,unique_path_indices=65,
                               failed_pose_count=len(failures),passes=not failures))
    return dict(schema="daedalus.shelf_preparation_vias.v1",sources={parent.ARCHIVE.name:SOURCE_SHA,
                source.SOURCE.name:source.SHA,parent.GRAVITY.name:parent.GRAVITY_SHA},
                **{k:ref[k] for k in ("source_task_id","design_sha256","policy_sha256","limits","payload_kg")},
                start_q_rad=start.tolist(),end_q_rad=end.tolist(),intervals_per_segment=32,
                straight_failed_indices=ref["failed_indices"],candidates=candidates,
                passing=[r["phase"] for r in candidates if r["passes"]],dynamic_replay=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
