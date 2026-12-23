"""Refine one observed fail/pass base-height transition for a specified endpoint clearance."""
import argparse
import json
import math
from core.assembly import forward_kinematics
from . import embodiment_independent_all_stock as stock

SOURCE = ("embodiment-independent-all-stock-v1.json", "064348ce2ffe330c3dc9d70ebffa8eef456f9f03f2995268c4ed02c0152a8758")
cad = stock.cad


def study(required_mm=1.):
    if not math.isfinite(required_mm) or required_mm < 0:
        raise ValueError("Expected finite nonnegative clearance requirement")
    load = cad.previous.route.design.prior.load
    bc = cad.previous.route.design.prior.clone.bc
    src = load(*SOURCE)
    parent = load(*stock.height_study.SOURCE)
    if src["contact_source_sha256"] != stock.height_study.SOURCE[1] or src["ordered_route_sha256"] != parent["ordered_route_sha256"]:
        raise ValueError("Contact source or route mismatch")
    kernel = cad.require_kernel()
    if kernel.name != "build123d":
        raise RuntimeError("Expected build123d/OpenCascade")
    cache = []
    for c in src["cases"]:
        old, = [o for o in parent["cases"] if o["design_sha256"] == c["baseline_design_sha256"]]
        arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json")) != c["baseline_design_sha256"]:
            raise ValueError("Parent design mismatch")
        for pose in old["endpoints"]:
            frames = forward_kinematics(arm,pose["q_rad"]).link_transforms
            rows = [r for r in c["rows"] if r["endpoint"]==pose["endpoint"]]
            if len(rows)!=10 or any(r["q_sha256"]!=bc._digest(pose["q_rad"]) for r in rows):
                raise ValueError("Endpoint evidence mismatch")
            for r in rows:
                a,b = r["pair"]
                other = None
                if a=="base_column":
                    link=arm.link(b)
                    section=link.genome.section
                    solid=cad.build_solid(link.length_m,section.outer_width_m,section.outer_height_m,
                                          section.wall_thickness_m,kernel,link_frame=True)
                    other=cad._place(solid,frames[b],kernel)
                elif r["baseline"]!=r["candidate"]:
                    raise ValueError("Invariant stock pair mismatch")
                cache.append((arm,r,frames["base_column"],other))

    def trial(height, anchor=None):
        outcomes=[]
        stocks={}
        for arm,row,frame,other in cache:
            if id(arm) not in stocks:
                copy=arm.model_copy(deep=True)
                link=copy.link("base_column")
                sec=link.genome.section
                sec.outer_height_m=height/1000
                base=cad.build_solid(link.length_m,sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m,
                                     kernel,link_frame=True)
                stocks[id(arm)]=(base,bc._digest(copy.model_dump(mode="json")),link.mass_kg(2700.))
            base,sha,mass=stocks[id(arm)]
            observed = row[anchor] if anchor else (row["baseline"] if other is None else
                                                   cad.measure(cad._place(base,frame,kernel),other))
            outcomes.append(dict(pair=row["pair"],endpoint=row["endpoint"],q_sha256=row["q_sha256"],design_sha256=sha,
                                 passes=observed["status"]=="positive_gap" and observed["common_volume_mm3"]==0
                                 and observed["distance_mm"]>=required_mm,**observed))
        failed=[r for r in outcomes if not r["passes"]]
        return dict(height_mm=height,base_mass_kg=mass,checked=len(outcomes),passed=len(outcomes)-len(failed),
                    minimum=min(outcomes,key=lambda r:r["distance_mm"]),failures=failed)

    lo,hi=90.,150.
    records=[trial(lo,"baseline"),trial(hi,"candidate")]
    bracket=None
    if records[0]["failures"] and not records[1]["failures"]:
        while hi-lo>.25:
            mid=(lo+hi)/2
            result=trial(mid)
            records.append(result)
            if result["failures"]:
                lo=mid
            else:
                hi=mid
        bracket=dict(observed_failure_mm=lo,observed_pass_mm=hi,width_mm=hi-lo)
    return dict(schema="daedalus.base_height_bracket.v1",source_sha256=SOURCE[1],
                route_sha256=src["ordered_route_sha256"],required_mm=required_mm,bracket=bracket,trials=records,
                scope="Observed opposite verdicts at two tested heights; no monotonicity or global minimum proved. "
                      "All nonadjacent stock pairs at eight endpoint poses only. Invariant pairs and anchors are archived. "
                      "No mounting, intermediate motion or engineering acceptance criterion inferred.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--required-mm",type=float,default=1.)
    print(json.dumps(study(parser.parse_args().required_mm),indent=2,allow_nan=False))
