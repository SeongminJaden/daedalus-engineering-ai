"""Bound moving-pin separation using source axis-aligned boxes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_workcell_camera_exposure import checked_tracks
from scripts.prepare_complex_workcell_motion import SOURCE, SHA, TRACKS, build


def minimum_gap(bounds_a, bounds_b, track_a, track_b):
    """Exact minimum AABB distance for piecewise-linear translations on [0, 1]."""
    a, b = np.asarray(bounds_a, dtype=float), np.asarray(bounds_b, dtype=float)
    if (a.shape != (2,3) or b.shape != (2,3) or not np.isfinite([a,b]).all()
            or np.any(a[0]>a[1]) or np.any(b[0]>b[1])):
        raise ValueError("Invalid bounds")

    def unpack(track):
        mode, times, xyz = track
        times, xyz = np.asarray(times,dtype=float), np.asarray(xyz,dtype=float)
        if (mode not in ("static","linear") or times.ndim!=1 or not len(times)
                or xyz.shape!=(len(times),3) or not np.isfinite(times).all()
                or not np.isfinite(xyz).all() or np.any(np.diff(times)<=0)):
            raise ValueError("Invalid translation track")
        return times, xyz

    ta, xa = unpack(track_a)
    tb, xb = unpack(track_b)
    def offset(t, times, xyz):
        return np.array([np.interp(t,times,xyz[:,i]) for i in range(3)])
    def gaps(t):
        da, db = offset(t,ta,xa), offset(t,tb,xb)
        return np.stack((np.zeros(3), a[0]+da-b[1]-db, b[0]+db-a[1]-da))

    times = sorted({0.,1.,*(float(t) for t in ta if 0<t<1),*(float(t) for t in tb if 0<t<1)})
    best = (float("inf"), 0.)
    for t0,t1 in zip(times,times[1:]):
        g0, g1 = gaps(t0), gaps(t1)
        slope = g1-g0
        cuts = {0.,1.}
        for axis in range(3):
            for i,j in ((0,1),(0,2),(1,2)):
                denominator = slope[i,axis]-slope[j,axis]
                if denominator:
                    u = (g0[j,axis]-g0[i,axis])/denominator
                    if 0<u<1:
                        cuts.add(float(u))
        cuts = sorted(cuts)
        for lo,hi in zip(cuts,cuts[1:]):
            active = np.argmax(g0+((lo+hi)/2)*slope,axis=0)
            c, v = g0[active,np.arange(3)], slope[active,np.arange(3)]
            vv = float(v@v)
            u = float(np.clip(-(c@v)/vv,lo,hi)) if vv else lo
            gap = c+u*v
            value = max(0.,float(gap@gap))
            best = min(best,(value,t0+u*(t1-t0)))
    return dict(minimum_gap_mm=1000*np.sqrt(best[0]), time_s=best[1])


def compare(candidate):
    if len(candidate)>256*1024*1024:
        raise ValueError("Candidate exceeds local size limit")
    source, _ = build()
    reference, returned = checked_tracks(source), checked_tracks(candidate)
    scene = trimesh.load_scene(SOURCE,process=False)
    boxes = []
    for name in TRACKS:
        transform, geom = scene.graph[name]
        if not np.allclose(transform,np.eye(4),rtol=0,atol=1e-12):
            raise ValueError("Expected identity source root")
        boxes.append(scene.geometry[geom].bounds)
    a,b = TRACKS
    if returned[a] is None or returned[b] is None:
        result = dict(status="unresolved")
    else:
        tracks = [reference[a], reference[b], returned[a], returned[b]]
        times = sorted({0., 1., *(float(t) for _, ts, _ in tracks for t in ts if 0<t<1)})
        def sample(track, t):
            _, ts, xyz = track
            return np.array([np.interp(t,ts,xyz[:,i]) for i in range(3)])
        errors = [np.linalg.norm((sample(tracks[0],t)-sample(tracks[1],t))
                                 -(sample(tracks[2],t)-sample(tracks[3],t))) for t in times]
        worst = int(np.argmax(errors))
        result = dict(status="bounded_model",
                      source=minimum_gap(*boxes,reference[a],reference[b]),
                      candidate=minimum_gap(*boxes,returned[a],returned[b]),
                      max_relative_translation_error_mm=float(errors[worst]*1000),
                      worst_relative_time_s=times[worst])
    return dict(schema="daedalus.workcell_pin_separation.v1", source_sha256=SHA,
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), pins=[a,b], **result,
                scope="Continuous AABB separation for translated source boxes only. Positive gap "
                "is a lower bound on source-shape separation. Overlap is inconclusive. Candidate "
                "geometry, other obstacles, contact and service provenance are unverified.")


def control():
    animated, frozen = build()
    return dict(schema="daedalus.workcell_pin_separation_controls.v1",
                identical=compare(animated), frozen=compare(frozen))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate",type=Path,nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else control(),
                     indent=2,allow_nan=False))
