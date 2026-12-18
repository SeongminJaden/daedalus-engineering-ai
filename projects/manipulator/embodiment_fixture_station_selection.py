"""Select an arm and update protocol on one development station; evaluate on the other."""
import json
import math

from .embodiment_fixture_blend_matrix import PROTOCOLS
from .embodiment_fixture_wrench import frozen

MATRIX_SHA="319a9ee12b76f039e9b060f5c0194da9b716fd4078ff719e99244dac40dc463f"
STATIONS=("panel_rows-01","panel_rows-02")
ROLES=("baseline","candidate")


def station_table(station,cells):
    if station not in STATIONS:
        raise ValueError("Expected a development station")
    phases={}
    for c in cells:
        key=c["role"],c["velocity_phase"]
        if c["task_id"]!=station or key in phases or key[0] not in ROLES or key[1] not in (0.,.5):
            raise ValueError("Mixed stations, unexpected phase or duplicate input")
        phases[key]=c
    table=[]
    for role in ROLES:
        for protocol in PROTOCOLS:
            failures=missing_dwell=0
            endpoints=[]
            for p in (0.,.5):
                outcome=phases.get((role,p),{}).get(protocol) or {}
                passed=(outcome.get("criterion") or {}).get("ever_qualified")
                failures+=passed is False
                missing_dwell+=type(passed) is not bool
                end=outcome.get("at_4s") or {}
                values=[end.get(k) for k in ("position_norm_m","angle_rad")]
                if all(type(v) in (int,float) and math.isfinite(v) and v>=0 for v in values):
                    endpoints.append(values)
            complete=len(endpoints)==2 and missing_dwell==0
            table.append(dict(role=role,protocol=protocol,dwell_failures=failures,unknown_dwell=missing_dwell,
                              endpoint_count=len(endpoints),complete=complete,
                              max_position_m=max(x[0] for x in endpoints) if complete else None,
                              max_angle_rad=max(x[1] for x in endpoints) if complete else None))
    return table


def select(table):
    assessed=[r for r in table if r["complete"]]
    if not assessed:
        return []
    def objective(row):
        return row["dwell_failures"],row["max_position_m"],row["max_angle_rad"]
    best=min(map(objective,assessed))
    return [row for row in assessed if objective(row)==best]


def transfer(selection_station,selection_table,evaluation_station,evaluation_table):
    if selection_station==evaluation_station or {selection_station,evaluation_station}!=set(STATIONS):
        raise ValueError("Selection and evaluation require distinct development stations")
    # Freeze every training tie before computing the retrospective evaluation benchmark.
    chosen=select(selection_table)
    benchmark=select(evaluation_table)
    outcomes=[]
    for train in chosen:
        test,=(r for r in evaluation_table if (r["role"],r["protocol"])==(train["role"],train["protocol"]))
        regret=None
        if test["complete"] and benchmark:
            best=benchmark[0]
            failure_gap=test["dwell_failures"]-best["dwell_failures"]
            regret=dict(extra_dwell_failures=failure_gap,
                        position_regret_m=test["max_position_m"]-best["max_position_m"] if failure_gap==0 else None,
                        signed_angle_difference_rad=test["max_angle_rad"]-best["max_angle_rad"])
        outcomes.append(dict(selection=train,evaluation=test,regret_vs_best_assessed=regret))
    return dict(selection_station=selection_station,evaluation_station=evaluation_station,
                selection_coverage_complete=all(r["complete"] for r in selection_table),
                evaluation_coverage_complete=all(r["complete"] for r in evaluation_table),
                selected=outcomes,evaluation_benchmark=benchmark)


def study():
    archive=frozen("embodiment-fixture-blend-matrix-v1.json",MATRIX_SHA)
    if archive["split"]!="development" or any(c["task_id"] not in STATIONS for c in archive["cases"]):
        raise ValueError("Expected only frozen development data")
    tables={s:station_table(s,[c for c in archive["cases"] if c["task_id"]==s]) for s in STATIONS}
    return dict(schema="daedalus.fixture_station_selection.v1",split="development",matrix_sha256=MATRIX_SHA,
                station_tables=tables,folds=[transfer(a,tables[a],b,tables[b]) for a,b in (STATIONS,STATIONS[::-1])],
                rule="Across both estimator origins minimize dwell failures, then worst final position norm (m), "
                     "then worst final orientation angle (rad). Preserve exact ties. A missing phase, endpoint or "
                     "dwell outcome leaves an option unassessed. Compare only complete options and flag incomplete coverage.",
                scope="Exploratory retrospective two-station comparison. Choose using only selection-station outcomes. "
                      "Evaluation-station optimum supplies a regret benchmark only. Neither fixture is an independent "
                      "reserved test; no policy update.",included_in_policy_scores=False)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
