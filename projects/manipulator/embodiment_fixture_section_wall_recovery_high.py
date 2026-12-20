"""Finish thin-wall three-update stiffness qualification and rerank the frozen designs."""
from copy import deepcopy
import json

from .embodiment_fixture_section_wall_recovery_matched import LOW_SHA, recovery
from .embodiment_fixture_section_wall_tradeoff import case_status, select

MATCHED_SHA="5bcdaca3e3ee782e4970c7c80ef45e427d8ba60580c8700fa6d56b9f02f2fd23"


def reconcile(trade,low,matched,high):
    if matched["prior_low_sha256"]!=LOW_SHA:
        raise ValueError("Inconsistent low-reading ancestry")
    designs=deepcopy(trade["designs"])
    design,=(d for d in designs if (d["actual_wall_mm"],d["updates"])==(5.90,3))
    remaining={(r["indicated_mm"],r["velocity_phase"]):r for r in design["cases"] if r["station"]==2}
    recovered=[]
    for archive,reading in ((low,5.88),(matched,5.90),(high,5.92)):
        if (archive["task_sha256"],archive["source_sha256"],archive["nominal_nm_rad"],archive["required_effective_margin_nm_rad"],
            archive["actual_mm"],archive["indicated_mm"],archive["updates"],archive["loss_fraction"])!=(
                recovery.TASK_SHA,[recovery.TRADE_SHA,recovery.HIGH_SHA],design["nominal_stiffness_nm_rad"],recovery.FLOOR,5.90,reading,3,.1):
            raise ValueError("Unexpected sizing evidence or task")
        if len(archive["cases"])!=2 or {r["velocity_phase"] for r in archive["cases"]}!={0.,.5}:
            raise ValueError("Missing or duplicate phases")
        for r in archive["cases"]:
            if r["indicated_mm"]!=reading or not r["archived_run_and_original_peaks_verified"]:
                raise ValueError("Unverified replay or wrong indicated wall")
            row=remaining.pop((reading,r["velocity_phase"]))
            if row["transfer_rms_m"]!=r["transfer_rms_m"]:
                raise ValueError("Recovered trajectory differs from frozen ranking")
            interval=r["interval_nm_rad"]
            if interval is not None:
                lo,hi=interval
                if row["lower_nm_rad"]!=lo:
                    raise ValueError("Recovered lower endpoint differs")
                status=case_status(r["status"]=="completed" and r["dwell"]["ever_qualified"] and not any(r["clip_counts"]),
                                   archive["nominal_nm_rad"],lo,hi,False)
                if status!="failed_rigid" and (status=="verified")!=r["passes_resized_support"]:
                    raise ValueError("Endpoint replay disagrees with support verdict")
                row.update(upper_or_verified_witness_nm_rad=hi,upper_is_witness=False,status=status)
            elif r["passes_resized_support"] is False:
                row["status"]="failed_support"
            recovered.append(dict(indicated_mm=reading,velocity_phase=r["velocity_phase"],interval_nm_rad=interval,
                                  effective_margin_nm_rad=r["effective_margin_nm_rad"],status=row["status"]))
    if remaining:
        raise ValueError("Incomplete condition inventory")
    decisions=[]
    for previous in trade["decisions"]:
        mass,cap=previous["mass_cap_kg"],previous["nominal_cap_nm_rad"]
        decisions.append(dict(mass_cap_kg=mass,nominal_cap_nm_rad=cap,station01=previous["station01"]["selected_verified"],
                              previous_both_stations=previous["both_stations"],
                              revised_both_stations=select(designs,mass,cap,[1,2])))
    return dict(high,schema="daedalus.fixture_section_wall_recovery_high.v1",prior_low_sha256=LOW_SHA,
                prior_matched_sha256=MATCHED_SHA,recovered_intervals=recovered,
                remaining_unassessed_cases=[[r["indicated_mm"],r["velocity_phase"]] for r in recovered
                                           if r["status"].startswith("unassessed")],decisions=decisions,
                scope=high["scope"]+" Selection replays the original two-station caps and archived RMS. "
                "Only the thin-wall three-update station 02 upper endpoints were newly qualified.")


def study():
    trade=recovery.ref.frozen("embodiment-fixture-section-wall-tradeoff-v1.json",recovery.TRADE_SHA)
    low=recovery.ref.frozen("embodiment-fixture-section-wall-recovery-v1.json",LOW_SHA)
    matched=recovery.ref.frozen("embodiment-fixture-section-wall-recovery-matched-v1.json",MATCHED_SHA)
    return reconcile(trade,low,matched,recovery.study(reading=5.92))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
