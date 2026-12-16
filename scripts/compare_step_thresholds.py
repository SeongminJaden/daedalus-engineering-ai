"""Compare two depth estimators on the archived job 400 angular grid."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def runs(angles, mask):
    """Return inclusive sample endpoints without interpolating crossings."""
    groups = []
    for i, active in enumerate(mask):
        if active:
            if not i or not mask[i-1]:
                groups.append(dict(first_deg=angles[i], last_deg=angles[i], samples=1))
            else:
                groups[-1].update(last_deg=angles[i], samples=groups[-1]["samples"]+1)
    return groups


def compare(angles, median, plane, threshold):
    if not angles or len(angles)!=len(median) or len(angles)!=len(plane):
        raise ValueError("Unpaired samples")
    if not all(map(math.isfinite, [*angles,*median,*plane,threshold])) or any(
            b<=a for a,b in zip(angles,angles[1:])):
        raise ValueError("Expected finite samples in angle order")
    # Each differing pair disagrees throughout (lower loss, higher loss].
    events = {}
    for a,b in zip(median,plane):
        lo,hi = sorted((a,b))
        events[lo] = events.get(lo,0)+1
        events[hi] = events.get(hi,0)-1
    count = peak = 0
    witness = None
    for loss,delta in sorted(events.items()):
        if count>peak:
            peak,witness = count,loss
        count += delta
    m = [x>=threshold for x in median]
    p = [x>=threshold for x in plane]
    return dict(median_count=sum(m), plane_count=sum(p),
                median_only=runs(angles,[a and not b for a,b in zip(m,p)]),
                plane_only=runs(angles,[b and not a for a,b in zip(m,p)]),
                max_disagreements=peak, example_threshold_um=witness)


def summarize(raw, threshold=600):
    data = json.loads(raw)
    angles = data["angles_deg"]
    rows = []
    for row in data["rows"]:
        median = [-x for x in row["step_change_um"]]
        plane = [-x for x in row["plane_step_change_um"]]
        rows.append(dict(pitch_um=row["pitch_um"], **compare(angles,median,plane,threshold)))
    return dict(planes_sha256=hashlib.sha256(raw).hexdigest(), site=data["site"],
                samples_per_width=len(angles), threshold_um=threshold, rows=rows)


def placement(raw, threshold=600):
    """Maximize the minimum sampled loss over both estimators and all widths."""
    data = json.loads(raw)
    angles = data["angles_deg"]
    if angles!=[312+i/20 for i in range(81)] or sorted(r["pitch_um"] for r in data["rows"])!=[250,500,1000]:
        raise ValueError("Expected the complete job 400 refinement grid")
    series = {(row["pitch_um"],label):row[key] for row in data["rows"]
              for label,key in (("median","step_change_um"),("plane","plane_step_change_um"))}
    if any(len(v)!=len(angles) or not all(map(math.isfinite,v)) for v in series.values()):
        raise ValueError("Incomplete angular series")
    lower = [min((-v[i],angle,width,label) for (width,label),v in series.items())
             for i,angle in enumerate(angles)]
    rows = []
    for radius in (0,2,5,6,10):
        windows = {i:min(lower[i-radius:i+radius+1]) for i in range(radius,len(angles)-radius)}
        best = max(windows,key=lambda i:(windows[i][0],-abs(i-40)))
        loss,angle,width,label = windows[best]
        rows.append(dict(radius_deg=radius/20, nominal_min_um=windows[40][0],
                         best_center_deg=angles[best], best_min_um=loss,
                         limiting_angle_deg=angle, pitch_um=width, estimator=label,
                         qualifying_centers=runs([angles[i] for i in windows],
                                                [v[0]>=threshold for v in windows.values()])))
    return dict(planes_sha256=hashlib.sha256(raw).hexdigest(),site=data["site"],
                nominal_deg=314,threshold_um=threshold,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--placement",action="store_true",help="Screen bounded angular placement errors")
    run = placement if parser.parse_args().placement else summarize
    path = Path("docs/physical_ai/workcell-web-400-angle-planes.json")
    print(json.dumps(run(path.read_bytes()),indent=2,allow_nan=False))
