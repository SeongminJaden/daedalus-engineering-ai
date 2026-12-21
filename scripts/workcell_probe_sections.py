"""Intersect vertical mesh slices with the probe disk and project onto grid phase."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_probe_phase import probe, OFFSETS

PARENT = "234a80edaa0ac6f43f501580019ea0437eda03efe6a10e00cb6562d9ff3f4441"


def union(intervals):
    result = []
    for lo, hi in sorted(intervals):
        if lo > hi:
            continue
        if result and result[-1][1] >= lo:
            result[-1][1] = max(result[-1][1],hi)
        else:
            result.append([lo,hi])
    return result


def section(tri, x, radius=probe.RADIUS):
    intervals = []
    for face in tri[(tri[:,:,0].min(axis=1)<=x) & (tri[:,:,0].max(axis=1)>=x)]:
        u,v = face[1:]-face[0]
        if abs(u[0]*v[2]-u[2]*v[0]) <= 1e-12:
            continue
        points = []
        for a,b in zip(face, np.roll(face,-1,axis=0)):
            if a[0] == x:
                points.append(a[1:])
            elif min(a[0],b[0]) < x < max(a[0],b[0]):
                points.append(a[1:]+(x-a[0])/(b[0]-a[0])*(b[1:]-a[1:]))
        if len(points) == 1:
            points.append(points[0])
        a,b = np.array(points)-[783.6,85]
        if max(a[0],b[0]) > 0:
            raise ValueError("Slice crosses the ray origin")
        d = b-a
        t = -(a@d)/(d@d) if d@d else 0.
        nearest = a+t*d
        slack = radius**2-nearest@nearest
        if slack < 0:
            continue
        span = np.sqrt(slack/(d@d)) if d@d else 0.
        lo,hi = max(0,t-span),min(1,t+span)
        if lo <= hi:
            left,right = sorted((a[1]+lo*d[1],a[1]+hi*d[1]))
            intervals.append((max(-2.,left),min(2.,right)))
    return union(intervals)


def phases(contacts, count):
    pitch = 4/count
    allowed = [[0.,pitch]]
    for windows in contacts.values():
        bands = union((max(0.,lo-origin),min(pitch,hi-origin))
                      for origin in np.arange(count)*pitch-2 for lo,hi in windows)
        allowed = union((max(a,c),min(b,d)) for a,b in allowed for c,d in bands)
    return dict(rays=count,pitch_mm=pitch,all_hit_phase_mm=allowed,
                fraction=sum(b-a for a,b in allowed)/pitch)


def study(export):
    grid = probe.archive("workcell-web-400-probe-phase.json",PARENT)
    baseline = probe.archive("workcell-web-400-probe-standoff.json",probe.PARENT)
    identity,_ = probe.inputs()
    cases = {}
    for key,path in (("source",probe.ROOT/"complex-workcell-001.glb"),("export",export)):
        tri = probe.scene(path,identity["sha256"][key])*1000
        low,high = tri.min(axis=1),tri.max(axis=1)
        tri = tri[(high[:,1]>=770.1)&(low[:,1]<=783.6)&(low[:,2]<=87)&(high[:,2]>=83)]
        contacts = {}
        for row in baseline["cases"][key]:
            x = row["x_mm"]
            windows = section(tri,x)
            if bool(windows) != (row["original"]["gap_mm"] <= 0):
                raise ValueError("Section differs from sphere reference")
            if windows:
                contacts[x] = windows
        for trial in grid["cases"][key]:
            step = len(trial["missed_x_mm_by_phase"])
            for i,misses in enumerate(trial["missed_x_mm_by_phase"]):
                predicted = [x for x,w in contacts.items()
                             if not any(a<=z<=b for a,b in w for z in OFFSETS[i::step])]
                if predicted != misses:
                    raise ValueError("Section differs from sampled rays")
        cases[key] = dict(contact_z_offsets_mm=contacts,
                          coverage=[phases(contacts,n) for n in (4,8,16,32,64,87,88,128)])
    return dict(schema="daedalus.probe_sections.v1",parent_sha256=PARENT,cases=cases,
                scope="Nominal route only. Common phase in [0,pitch), first ray at -2 mm plus phase. "
                "Floating point intervals on 131 discrete X sections. Empty contact set passes vacuously.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
