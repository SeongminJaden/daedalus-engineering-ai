"""Size a 3.5 mm two-blade head under a bounded lateral command error."""
from hashlib import sha256
import json

from scripts.workcell_jacket_margin import DATA, SOURCE, optimize
from scripts.workcell_jacket_placement_band import WIDTH

MARGIN = "57f3bbe6473cc6d8e5ae0c6f51d16bf7f42038ddca8f19dc532b16b3f3cc9e0c"
ERROR = .010


def size(fine,count,cap,error=ERROR):
    if count<1 or len(fine)%count or not 0<=error<WIDTH/2:
        raise ValueError("Expected equal bins and a valid lateral error")
    step = len(fine)//count
    # Undo the original half-width, then reserve the execution error on each side.
    extra = WIDTH/2-error
    intervals = [(max(a for a,b in fine[i:i+step])-extra,min(b for a,b in fine[i:i+step])+extra)
                 for i in range(0,len(fine),step)]
    solution = optimize(intervals,cap)
    radius = solution["margin_mm"]
    return dict(bin_count=count,command_cap=cap,commands=solution["commands"],
                limiting_width_mm=None if radius is None else 2*radius,
                checks=[dict(width_mm=w,side_margin_mm=radius-w/2) for w in (2.54,2.55,2.57,2.58,2.60)]
                       if radius is not None else [])


def study():
    def load(key,expected):
        raw = (DATA/f"workcell-jacket-{key}-v1.json").read_bytes()
        if sha256(raw).hexdigest()!=expected:
            raise ValueError("Changed shift archive")
        return json.loads(raw)
    old = load("commands",SOURCE)
    reference = load("margin",MARGIN)
    if old["width_mm"]!=WIDTH or old["length_mm"]!=3.5 or reference["source_sha256"]!=SOURCE:
        raise ValueError("Unexpected blade control")
    result = dict(schema="daedalus.jacket_width.v1",job=400,source_sha256=[SOURCE,MARGIN],
                  execution_error_mm=ERROR,length_mm=old["length_mm"],center_mm=old["center_mm"],
                  scope="Blades 1 and 4 on the archived pitch. Common additive lateral error, exact bin "
                        "identification over +/-1 mm. Limiting width allows tangency.")
    for key in ("source","export"):
        fine = old[key]["fine_intervals_mm"]
        result[key] = [size(fine,n,k) for n in (1,8,32,128) for k in (1,2,4,8) if k<=n]
    return result


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
