"""Extend the immutable v1 evidence index with two station 02 upper-endpoint observations."""
import argparse
from collections import Counter
from copy import deepcopy
import json

from . import embodiment_wall_profile_station_upper as upper

v1=upper.v1
PRIMARY_FILE="embodiment-wall-profile-station-upper-v1.json"
PRIMARY_SHA="4961893892ba7e87651d6634112977043c72724eb8df4dd0400f822b1020ce28"


def extend(parent,primary,control):
    if (primary["source_sha256"][upper.PARENT_FILE]!=upper.PARENT_SHA or primary["split"]!=parent["split"] or
        primary["task_sha256"]!=upper.transfer.station.TASK_SHA or primary["task_id"]!=upper.transfer.station.TASK or
        primary["physical_wall_mm"]!=5.98 or primary["fractions"]!=parent["fractions"] or primary["limits"]!=parent["limits"]):
        raise ValueError("Incompatible parent or primary evidence")
    cases=primary["cases"]
    if sorted((c["assignment"],c["velocity_phase"]) for c in cases)!=sorted(upper.CELLS):
        raise ValueError("Expected exactly the two new assignment and phase combinations")
    result=deepcopy(parent)
    for c in cases:
        name=c["assignment"]
        record=v1.query(result,primary["task_id"],5.98,name,c["velocity_phase"])
        if record["status"]!="unknown" or record["source_file"] is not None:
            raise ValueError("Attempt to replace a previously assessed cell")
        trial=c["trial"]
        score=upper.transfer.factorial.pair.prior.matrix.cell(0 if name=="matched" else -20,trial,control)
        if c["verdict"]["all_pass"]!=score["passed"]:
            raise ValueError("Archived pass disagrees with replayed checks")
        record.update(status="pass" if score["passed"] else "fail",evidence_role="wall_transfer",
                      metrics=v1.midpoint.metrics(trial),failure_reasons=score["failure_reasons"],
                      source_file=PRIMARY_FILE,source_sha256=PRIMARY_SHA)
    counts=Counter(row["status"] for row in result["records"])
    result.update(schema="daedalus.wall_profile_evidence.v2",parent_file=upper.PARENT_FILE,parent_sha256=upper.PARENT_SHA,
                  counts={k:counts[k] for k in ("pass","fail","unknown")})
    result["sources"][PRIMARY_FILE]=PRIMARY_SHA
    return result


def study():
    parent=v1.ref.frozen(upper.PARENT_FILE,upper.PARENT_SHA)
    primary=v1.ref.frozen(PRIMARY_FILE,PRIMARY_SHA)
    name="embodiment-wall-lower-endpoint-v1.json"
    control=v1.ref.frozen(name,parent["sources"][name])
    return extend(parent,primary,control)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--station",choices=v1.STATIONS)
    parser.add_argument("--wall-mm",choices=v1.WALLS,type=float)
    parser.add_argument("--assignment",choices=v1.ASSIGNMENTS)
    parser.add_argument("--velocity-phase",choices=v1.PHASES,type=float)
    args=parser.parse_args()
    coords=[getattr(args,k) for k in v1.KEYS]
    if any(v is None for v in coords) and any(v is not None for v in coords):
        parser.error("Supply all four coordinates for a lookup")
    report=study()
    print(json.dumps(report if coords[0] is None else v1.query(report,*coords),indent=2,sort_keys=True,allow_nan=False))
