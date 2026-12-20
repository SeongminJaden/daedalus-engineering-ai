"""Select a frozen support and adoption schedule from two development stations."""
import argparse
import json
import math

from .embodiment_fixture_section_adoption_matrix import LOW_SHA, SOURCE, ref
from .embodiment_fixture_section_adoption_transfer import MATRIX_SHA
from .embodiment_fixture_section_adoption_design import THREE_SHA
from .embodiment_fixture_section_support_tolerance import check

HIGH_SHA="2ca6e38c0256382ebc0731bf6587dbeebaab56ec465f6d100f8923d6f8a5e608"
SOURCES={
    "adoption-matrix":MATRIX_SHA, "adoption-high":HIGH_SHA,
    "adoption-low":LOW_SHA, "adoption-three":THREE_SHA, "origin-matrix":SOURCE,
}
CAPS=(2_000_000,2_010_000,2_030_000)
CELLS={(w,p) for w in (5.88,5.90,5.92) for p in (0.,.5)}


def rigid(run):
    if "criterion" in run:
        dwell=run["criterion"]
        rms=run["transfer_position_rms_m"]
    else:
        dwell=run["dwell"]
        rms=run["transfer_rms_m"]
    return dict(completed=run["status"]=="completed",dwell_pass=dwell["ever_qualified"],
                clip_count=sum(run["clip_counts"]),transfer_rms_m=rms)


def evidence():
    data={k:ref.frozen(f"embodiment-fixture-section-{k}-v1.json",v) for k,v in SOURCES.items()}
    sizing=data["adoption-matrix"]
    transfers={(c["indicated_mm"],c["velocity_phase"]):c for c in data["adoption-high"]["cases"]}
    three={(5.88,c["velocity_phase"]):c["three_updates"]["run"] for c in data["adoption-low"]["cases"]}
    three.update({(c["indicated_mm"],0.):c["three_updates"] for c in data["adoption-three"]["cases"]})
    three.update({(c["indicated_mm"],.5):c["run"] for c in sizing["new_half_bin_runs"]})
    four={(c["indicated_mm"],p):c[label]["metrics"] for c in data["origin-matrix"]["cases"] if c["actual_mm"]==5.90
          for p,label in ((0.,"zero"),(.5,"half"))}
    intervals={(c["indicated_mm"],c["velocity_phase"]):c["intervals"] for c in sizing["cases"]}
    if any(set(table)!=CELLS for table in (three,four,intervals,transfers)):
        raise ValueError("Incomplete development evidence")
    designs=[]
    for updates,name,records in ((3,"three",three),(4,"four",four)):
        nominal=math.ceil(sizing["common_sizing"][name]["minimum_nominal_nm_rad"])
        if nominal*9/10!=data["adoption-high"][name+"_effective_stiffness_nm_rad"]:
            raise ValueError("Station 02 used a different support")
        rows=[]
        for reading,phase in sorted(CELLS):
            cell=(reading,phase)
            section=intervals[cell][name]
            sized=check({name:section},nominal,.10)[name] if section is not None else None
            t=transfers[cell][name+"_updates"]
            observed=t["rating"] if updates==3 else t["full_support_check"]
            for station,run,rating in (("panel_rows-01",records[cell],sized),
                                       ("panel_rows-02",t["run"] if updates==3 else t,observed)):
                rows.append(dict(task_id=station,indicated_mm=reading,velocity_phase=phase,
                                 support_pass=rating["passes"] if rating else None,**rigid(run)))
        scored=[r for r in rows if r["completed"] and r["transfer_rms_m"] is not None]
        worst=max((r["transfer_rms_m"] for r in scored),default=None)
        failed=[r for r in rows if not (r["completed"] and r["support_pass"] and r["dwell_pass"] and
                r["clip_count"]==0 and r["transfer_rms_m"] is not None)]
        designs.append(dict(updates=updates,nominal_stiffness_nm_rad=nominal,checked_cases=len(rows),failed_cases=failed,
                            worst_transfer_rms_m=worst,worst_witnesses=[r for r in scored if r["transfer_rms_m"]==worst],
                            cases=rows))
    return designs


def choose(designs,cap):
    if not math.isfinite(cap) or cap<=0:
        raise ValueError("Stiffness cap must be finite and positive")
    screened=[]
    for d in designs:
        margin=cap-d["nominal_stiffness_nm_rad"]
        reasons=[]
        if margin<0:
            reasons.append("nominal_stiffness_exceeds_cap")
        if d["checked_cases"]!=12 or d["failed_cases"] or d["worst_transfer_rms_m"] is None:
            reasons.append("incomplete_or_failed_development_evidence")
        screened.append(dict(updates=d["updates"],stiffness_headroom_nm_rad=margin,reasons=reasons,
                             eligible=not reasons,worst_transfer_rms_m=d["worst_transfer_rms_m"]))
    best=min((r["worst_transfer_rms_m"] for r in screened if r["eligible"]),default=None)
    selected=[r["updates"] for r in screened if r["eligible"] and r["worst_transfer_rms_m"]==best]
    return dict(nominal_cap_nm_rad=cap,status="selected" if selected else "no_feasible_design",
                selected_updates=selected,design_checks=screened)


def study(caps=CAPS):
    designs=evidence()
    return dict(schema="daedalus.fixture_section_design_selector.v1",source_sha256=SOURCES,split="development",
                designs=designs,decisions=[choose(designs,cap) for cap in caps],
                scope="Only two frozen designs. Apply the cap to installed nominal stiffness, screen up to 10% loss "
                      "for sampled displacement, and minimize worst transfer RMS among qualifying designs. "
                      "Station 01 supplied sizing data; station 02 tested transfer. Rigid tracking and dwell "
                      "do not model structural feedback. No held-out scoring.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cap-nm-rad",type=float,nargs="+",default=CAPS,help="One or more nominal support stiffness caps")
    args=parser.parse_args()
    try:
        print(json.dumps(study(args.cap_nm_rad),indent=2,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
