"""Bracket the first sub-threshold surface gap along an oriented source window."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.compare_workcell_camera_exposure import checked_tracks
from scripts.measure_workcell_rail_surfaces import OBSTACLES
from scripts.prepare_complex_workcell_motion import SOURCE, SHA, TRACKS, build


def bracket(tree, triangles, track, start, end, threshold_mm=1., tolerance_s=.001, max_samples=128):
    if (not np.isfinite([start,end,threshold_mm,tolerance_s]).all() or not 0<=start<=1
            or not 0<=end<=1 or start==end or threshold_mm<=0 or tolerance_s<=0
            or type(max_samples) is not int or max_samples<2):
        raise ValueError("Invalid directed window or budget")
    if track is None:
        return dict(status="unresolved",reason="missing_track",samples=[])
    mode, times, xyz = track
    times, xyz = np.asarray(times,dtype=float), np.asarray(xyz,dtype=float)
    if (mode not in ("static","linear") or times.ndim!=1 or not len(times)
            or xyz.shape!=(len(times),3) or not np.isfinite(times).all()
            or not np.isfinite(xyz).all() or np.any(np.diff(times)<=0)):
        raise ValueError("Invalid track")
    def offset(t):
        return np.array([np.interp(t,times,xyz[:,i]) for i in range(3)])
    samples = {}
    def sample(t):
        if t not in samples:
            if len(samples)>=max_samples:
                return None
            row=tree.gap(triangles+offset(t))
            if row["status"]!="measured":
                return None
            samples[t]=row["gap_mm"]
        return samples[t]
    def finish(status, **extra):
        return dict(status=status,samples=[dict(time_s=t,gap_mm=g) for t,g in samples.items()],**extra)
    first=sample(start)
    if first is None:
        return finish("unresolved",reason="surface_budget")
    if first<threshold_mm:
        return finish("already_below",witness_time_s=start,witness_gap_mm=first)
    knots=[start,*sorted((float(t) for t in times if min(start,end)<t<max(start,end)),
                         reverse=end<start),end]
    stack=list(reversed(list(zip(knots,knots[1:]))))
    while stack:
        a,b=stack.pop()
        mid=(a+b)/2
        gap=sample(mid)
        if gap is None:
            return finish("unresolved",reason="surface_or_sample_budget",safe_prefix_end_s=a)
        # Each segment has constant translation velocity. Distance is 1-Lipschitz.
        lower=gap-float(np.linalg.norm(offset(b)-offset(a)))*500-1e-8
        if lower>=threshold_mm:
            continue
        if abs(b-a)<=tolerance_s or mid in (a,b):
            # Probe at most one extra tolerance forward along the directed window.
            direction=1 if end>start else -1
            probe=min(end,b+tolerance_s*direction) if direction>0 else max(end,b-tolerance_s)
            witness=None
            for t in (mid,b,probe):
                g=sample(t)
                if g is None:
                    return finish("unresolved",reason="surface_or_sample_budget",safe_prefix_end_s=a)
                if g<threshold_mm:
                    witness=(t,g)
                    break
            if witness:
                return finish("bracketed_first_below",safe_prefix_end_s=a,
                              witness_time_s=witness[0],witness_gap_mm=witness[1],
                              bracket_width_s=abs(witness[0]-a))
            return finish("unresolved",reason="unresolved_near_threshold",safe_prefix_end_s=a)
        stack.extend([(mid,b),(a,mid)])
    return finish("clear_entire_window")


def compare(candidate):
    if len(candidate)>256*1024*1024:
        raise ValueError("Candidate exceeds local size limit")
    source,_=build()
    tracks=checked_tracks(candidate)
    scene=trimesh.load_scene(SOURCE,process=False)
    def triangles(name):
        transform,geom=scene.graph[name]
        mesh=scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        return np.asarray(mesh.triangles)
    rows=[]
    for name,start,end in zip(TRACKS,(.25,.5),(0.,.25),strict=True):
        pin=triangles(name)
        for obstacle in OBSTACLES[name]:
            row=bracket(SurfaceTree(triangles(obstacle)),pin,tracks[name],start,end)
            rows.append(dict(node=name,obstacle=obstacle,directed_window_s=[start,end],**row))
    return dict(schema="daedalus.workcell_clearance_transition.v1",source_geometry_sha256=SHA,
                reference_motion_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),threshold_mm=1.,
                rows=rows,service_provenance_verified=False,
                scope="First sub-threshold unsigned source-surface gap in reverse-time lift windows. "
                      "Bounds use translation only. Other obstacles, containment, returned geometry "
                      "and physical contact are unverified.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate",type=Path,nargs="?")
    args=parser.parse_args()
    source,frozen=build()
    result=compare(args.candidate.read_bytes()) if args.candidate else dict(
        identical=compare(source),frozen=compare(frozen))
    print(json.dumps(result,indent=2,allow_nan=False))
