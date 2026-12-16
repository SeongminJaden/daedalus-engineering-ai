"""Compare two depth estimators on the archived job 400 angular grid."""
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


if __name__=="__main__":
    path = Path("docs/physical_ai/workcell-web-400-angle-planes.json")
    print(json.dumps(summarize(path.read_bytes()),indent=2,allow_nan=False))
