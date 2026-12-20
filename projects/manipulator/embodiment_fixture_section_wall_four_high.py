"""Complete four-update thin-wall recovery and replay all four two-station design choices."""
from copy import deepcopy
import json

from .embodiment_fixture_section_wall_four_matched import LOW_SHA, four
from .embodiment_fixture_section_wall_tradeoff import case_status, select

MATCHED_SHA="5f6253d0b087d52ed0619ba268eabfc7545d63f3a4151500019297a1c3d37738"


def reconcile(trade,three,low,matched,high):
    if matched["prior_low_sha256"]!=LOW_SHA or three["remaining_unassessed_cases"]:
        raise ValueError("Inconsistent earlier qualification")
    designs=deepcopy(trade["designs"])
    intervals={}
    for n in (3,4):
        design,=(d for d in designs if (d["actual_wall_mm"],d["updates"])==(5.90,n))
        if n==3:
            records=three["recovered_intervals"]
        else:
            records=[]
            for archive,reading in ((low,5.88),(matched,5.90),(high,5.92)):
                if (archive["source_sha256"],archive["actual_mm"],archive["updates"],archive["nominal_nm_rad"],
                    archive["task_sha256"],archive["indicated_mm"],archive["required_effective_margin_nm_rad"],archive["loss_fraction"])!=(
                        [four.recovery.TRADE_SHA,four.THREE_SHA,four.recovery.HIGH_SHA,four.GEOMETRY_SHA],
                        5.90,4,design["nominal_stiffness_nm_rad"],four.recovery.TASK_SHA,reading,four.recovery.FLOOR,.1):
                    raise ValueError("Wrong support, provenance or reading")
                if len(archive["cases"])!=2 or {(r["indicated_mm"],r["velocity_phase"]) for r in archive["cases"]}!={(reading,0.),(reading,.5)}:
                    raise ValueError("Missing or duplicate reading/phase")
                records.extend(archive["cases"])
        cells={(r["indicated_mm"],r["velocity_phase"]):r for r in records}
        if len(cells)!=6 or len(records)!=6:
            raise ValueError("Expected six matched intervals")
        for row in design["cases"]:
            if row["station"]!=2:
                continue
            r=cells.pop((row["indicated_mm"],row["velocity_phase"]))
            if n==4 and (not r["archived_metrics_and_peaks_verified"] or r["transfer_rms_m"]!=row["transfer_rms_m"]):
                raise ValueError("Unverified trajectory")
            interval=r["interval_nm_rad"]
            if interval is None:
                if n==3:
                    row["status"]=r["status"]
                elif r["status"]!="completed":
                    row["status"]="failed_rigid"
                else:
                    row["status"]="failed_support" if r["passes_resized_support"] is False else "unassessed_support"
                continue
            lo,hi=interval
            if lo!=row["lower_nm_rad"]:
                raise ValueError("Incompatible interval lower endpoint")
            passed=n==3 or (r["status"]=="completed" and r["dwell"]["ever_qualified"] and not any(r["clip_counts"]))
            status=case_status(passed,design["nominal_stiffness_nm_rad"],lo,hi,False)
            if (n==3 and status!=r["status"]) or (n==4 and passed and (status=="verified")!=r["passes_resized_support"]):
                raise ValueError("Recovered interval and archived verdict disagree")
            row.update(upper_or_verified_witness_nm_rad=hi,upper_is_witness=False,status=status)
        intervals[str(n)]=[r for r in design["cases"] if r["station"]==2]
    prior={(r["mass_cap_kg"],r["nominal_cap_nm_rad"]):r["revised_both_stations"] for r in three["decisions"]}
    decisions=[]
    for r in trade["decisions"]:
        m,k=r["mass_cap_kg"],r["nominal_cap_nm_rad"]
        decisions.append(dict(mass_cap_kg=m,nominal_cap_nm_rad=k,station01=r["station01"]["selected_verified"],
                              original=r["both_stations"]["selected_verified"],after_three=prior[m,k]["selected_verified"],
                              final_both_stations=select(designs,m,k,[1,2])))
    return dict(high,schema="daedalus.fixture_section_wall_four_high.v1",prior_low_sha256=LOW_SHA,
                prior_matched_sha256=MATCHED_SHA,recovered_station02_cases=intervals,decisions=decisions,
                remaining_unassessed_cases=[[r["indicated_mm"],r["velocity_phase"]] for r in intervals["4"] if r["status"].startswith("unassessed")],
                scope="Rank the four frozen wall and schedule combinations by worst tracking RMS over twelve discrete "
                      "development cases per design. Mass covers forearm only. Structural intervals use one-way sampled "
                      "loads. Original motion summaries and peak witnesses were replayed; original full trace digest unavailable.")


def study():
    ref=four.recovery.ref
    trade=ref.frozen("embodiment-fixture-section-wall-tradeoff-v1.json",four.recovery.TRADE_SHA)
    three=ref.frozen("embodiment-fixture-section-wall-recovery-high-v1.json",four.THREE_SHA)
    low=ref.frozen("embodiment-fixture-section-wall-four-v1.json",LOW_SHA)
    matched=ref.frozen("embodiment-fixture-section-wall-four-matched-v1.json",MATCHED_SHA)
    return reconcile(trade,three,low,matched,four.study(reading=5.92))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
