"""Freeze eight-plane layouts before translating a local synthetic cable displacement."""
from hashlib import sha256
import json

from scripts.separator_envelope import DATA, SOURCE, jackets, extremes, control
from scripts.separator_probes import COUNT, SPAN, required

PLANS = {"web-400":"81a806b82b135c01c61621d2be3f3b03e21f72f39486d9617824b8e798d16f28",
         "control":"ba78eee1146c48cfb9a1bcc299ec0e301f9f6893f838e225fd4206f4d7af65c8"}
GAP_MM = 6.40


def layouts():
    result = {}
    for key,digest in PLANS.items():
        raw = (DATA/f"separator-probes-{key}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed inspection plan")
        for row in json.loads(raw)["rows"]:
            if row["step_mm"]==0:
                name = key if row["rule"]=="extrema" else "uniform"
                if result.setdefault(name,row["x_m"])!=row["x_m"]:
                    raise ValueError("Inconsistent uniform positions")
    return result


def study():
    plans = layouts()
    source = (DATA/"jacket-separator-001.glb").read_bytes()
    if sha256(source).hexdigest()!=SOURCE:
        raise ValueError("Changed source")
    refs = jackets(source)
    centers = {k:extremes(m,None)[:,2].mean() for k,m in refs.items()}
    baseline = {name:max(required(m,centers[k],xs) for k,m in refs.items() if k!="cable-4")
                for name,xs in plans.items()}
    rows = []
    for x in range(75,1076,10):
        blob = control(x/1000)
        mesh = jackets(blob)["cable-4"]
        center = centers["cable-4"]
        values = {name:max(baseline[name],required(mesh,center,xs)) for name,xs in plans.items()}
        truth = float(abs(extremes(mesh,SPAN)[:,2]-center).max())*2000
        if truth<=GAP_MM:
            raise ValueError("Expected obstructed control")
        rows.append(dict(center_mm=x,sha256=sha256(blob).hexdigest(),reference_required_mm=truth,
                         measured_mm=values,missed_by=[name for name,v in values.items() if v<=GAP_MM]))
    return dict(schema="daedalus.separator_probe_transfer.v1",source_sha256=SOURCE,
                plan_sha256=PLANS,planes_per_plan=COUNT,positions_m=plans,opening_mm=GAP_MM,
                misses={k:sum(k in row["missed_by"] for row in rows) for k in plans},rows=rows,
                scope="Local synthetic sweep. Only cable 4 moves. No probe is selected from a test mesh. "
                      "The shifted positions are correlated and do not represent field frequencies.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
