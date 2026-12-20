"""Size one nominal rotational support from archived development stiffness intervals."""
from fractions import Fraction
from itertools import product
import json
import math

from . import embodiment_wall_profile_evidence as evidence
from .embodiment_fixture_section_support_tolerance import rounded

INDEX = "embodiment-wall-profile-evidence-v7.json"
INDEX_SHA = "9cb228cef17ccbf265c58bdb0439e4fd382f08fe5d666321b575d87601ff84b2"
MIDPOINT = "embodiment-development-compliance-v4.json"
MIDPOINT_SHA = "071a36fbf68d9ba74cf1222b5eb6d95f922e21be17cc336cf339417e58268fa6"


def size(rows, limits):
    if not rows:
        raise ValueError("At least one complete stiffness interval required")
    retained = 1-Fraction(str(limits["loss_fraction"]))
    reserve = Fraction(limits["required_margin_nm_rad"])
    if not 0 < retained <= 1 or reserve < 0:
        raise ValueError("Invalid retained fraction or reserve")
    lo = max(r["lower_nm_rad"] for r in rows)
    nominal = rounded((Fraction(lo)+reserve)/retained,True)
    def replay(rating):
        shortage = [r["condition"] for r in rows if Fraction(rating)*retained < Fraction(r["lower_nm_rad"])+reserve]
        excess = [r["condition"] for r in rows if r["upper_nm_rad"] is not None and rating>r["upper_nm_rad"]]
        return dict(rating_nm_rad=rating,passes=not (shortage or excess), insufficient=shortage,above_upper=excess,
                    worst_effective_margin_after_reserve_nm_rad=rounded(Fraction(rating)*retained-Fraction(lo)-reserve,False))
    at = replay(nominal)
    before = replay(math.nextafter(nominal,-math.inf))
    if before["passes"]:
        raise ValueError("Preceding nominal rating unexpectedly passes")
    return dict(conditions=len(rows), required_effective_nm_rad=lo,minimum_nominal_nm_rad=nominal if at["passes"] else None,
                binding_cases=[r["condition"] for r in rows if r["lower_nm_rad"]==lo],
                threshold_replay=at,preceding_replay=before,installed_replay=replay(limits["nominal_nm_rad"]))


def study():
    idx=evidence.ref.frozen(INDEX,INDEX_SHA)
    mid=evidence.ref.frozen(MIDPOINT,MIDPOINT_SHA)
    if idx["split"]!="development" or mid["split"]!="development":
        raise ValueError("Development archives required")
    roster=set(product(evidence.STATIONS,evidence.WALLS,evidence.ASSIGNMENTS,evidence.PHASES))
    seen=set()
    rows=[]
    loaded={}
    for record in idx["records"]:
        key=tuple(record[k] for k in evidence.KEYS)
        if key not in roster or key in seen or record["status"]=="unknown":
            raise ValueError("Missing or duplicate development condition")
        seen.add(key)
        filename=record["source_file"]
        sha=idx["sources"][filename]
        if sha!=record["source_sha256"]:
            raise ValueError("Primary source digest mismatch")
        if filename not in loaded:
            loaded[filename]=evidence.ref.frozen(filename,sha)
        source=loaded[filename]
        fractions=source.get("selected",source).get("fractions")
        if isinstance(fractions,dict):
            fractions=fractions["retimed"]
        if (source["split"]!="development" or source["task_id"]!=key[0] or
            source.get("physical_wall_mm",source.get("actual_wall_mm"))!=key[1] or fractions!=idx["fractions"]):
            raise ValueError("Unexpected task, wall, schedule or split")
        candidate,=(c for c in source.get("new_trials", source["cases"]) if (c["assignment"],c["velocity_phase"])==key[2:])
        trial=candidate["trial"] if "trial" in candidate else candidate["trials"]["retimed"]
        s=trial["support"]
        if (trial["sample_count"]!=768 or not s or s["upper_is_witness"] or
            record["metrics"]["effective_margin_nm_rad"]!=s["effective_margin_nm_rad"]):
            raise ValueError("Unassessed or inconsistent stiffness interval")
        rows.append(dict(condition=dict(zip(evidence.KEYS,key,strict=True)),source_file=filename,
                         lower_nm_rad=s["lower_nm_rad"],upper_nm_rad=s["upper_or_witness_nm_rad"],
                         archived_minimum_nominal_nm_rad=s["minimum_verified_nominal_nm_rad"]))
        if size(rows[-1:],idx["limits"])["minimum_nominal_nm_rad"]!=s["minimum_verified_nominal_nm_rad"]:
            raise ValueError("Per-condition nominal rating differs from source")
    if seen!=roster:
        raise ValueError("Incomplete development roster")
    mid_rows=[r for r in rows if r["condition"]["wall_mm"]==5.96]
    midpoint=size(mid_rows,idx["limits"])
    upper=min((r["upper_nm_rad"] for r in mid_rows if r["upper_nm_rad"] is not None),default=None)
    if mid["common_effective_interval_nm_rad"] != [midpoint["required_effective_nm_rad"],upper]:
        raise ValueError("Independent midpoint interval mismatch")
    full=size(rows,idx["limits"])
    return dict(schema="daedalus.development_support_rating.v1",split="development",
                source_sha256={INDEX:INDEX_SHA,MIDPOINT:MIDPOINT_SHA,**{f:idx["sources"][f] for f in loaded}},
                limits=idx["limits"],rows=rows,all_conditions=full,midpoint=midpoint,
                additional_nominal_vs_midpoint_nm_rad=full["minimum_nominal_nm_rad"]-midpoint["minimum_nominal_nm_rad"]
                if full["minimum_nominal_nm_rad"] is not None and midpoint["minimum_nominal_nm_rad"] is not None else None,
                scope="Archived displacement intervals on 24 sampled rigid development trajectories. Reserve applies at "
                      "maximum loss. Finite upper bounds apply at full nominal rating. No new simulation or hardware evidence.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
