"""Shortest seventh-degree ramp under the three original quintic peak limits."""
import argparse
import json
import math
from pathlib import Path

from scripts.workcell_probe_septic import SEPTIC, metrics, ramps

PARENT = "7e7ac478e22c1bb6d368d0de4cab2cf5174eb81e59ae5da22d3978e6b675565b"
ORDERS = {"velocity_mm_s":1,"acceleration_mm_s2":2,"jerk_mm_s3":3}


def stretch(ref):
    return {k:(ref["septic"][k]/ref["quintic"][k])**(1/order)
            for k,order in ORDERS.items()}


def study(export):
    prior = ramps.archive("workcell-web-400-probe-septic.json",PARENT)
    baseline = ramps.archive("workcell-web-400-probe-ramps.json",prior["parent_sha256"])
    lengths = [r["ramp_mm"]*7/6 for r in baseline["cases"]]
    run = ramps.study(export,extra_lengths=lengths)
    if run["cases"][:len(lengths)]!=baseline["cases"]:
        raise ValueError("Original bounds changed")
    cases = []
    for row,base in zip(run["cases"][len(lengths):],baseline["cases"],strict=True):
        checks = []
        for ref in prior["cases"]:
            if ref["ramp_mm"]!=base["ramp_mm"]:
                continue
            factors = stretch(ref)
            if not math.isclose(max(factors.values()),7/6,abs_tol=1e-12,rel_tol=0):
                raise ValueError("Unexpected governing constraint")
            speed = ref["axial_mm_s"]
            result = metrics(SEPTIC,run["lift_mm"],row["ramp_mm"]/speed)
            if any(result[k]>ref["quintic"][k]*(1+1e-12) for k in ORDERS):
                raise ValueError("Peak exceeds original limit")
            checks.append(dict(speed_mm_s=speed,required_ratios=factors,retimed=result))
        cases.append(dict(original_mm=base["ramp_mm"],extended_mm=row["ramp_mm"],
                          bounds_mm=row["lower_mm"],breakpoints_mm=row["breakpoints_mm"],
                          integrated_lift_mm2=row["lift_integral_mm2"],
                          added_area_mm2=row["lift_integral_mm2"]-base["lift_integral_mm2"],
                          checks=checks))
    return dict(schema="daedalus.probe_retime.v1",parent_sha256=PARENT,cases=cases,
                scope="Fixed X speed, plateau and lift. Stretch each monotone ramp into the "
                "flat approach or departure. Bounds apply only to the prescribed sphere path.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
