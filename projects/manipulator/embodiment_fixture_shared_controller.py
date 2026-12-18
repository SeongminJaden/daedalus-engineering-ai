"""Retrospective cost of using one payload-update protocol on a fixed arm at both stations."""
from itertools import product
import json

from .embodiment_fixture_station_selection import MATRIX_SHA, PROTOCOLS, ROLES, STATIONS, select
from .embodiment_fixture_wrench import frozen

SOURCE_SHA="ce00dd14f973d5a2c172db8ccc480506ec560f9c1fb1f3263878778bfa4953b5"


def score(role,protocols,index):
    station_rows=[index.get((task,role,policy)) for task,policy in zip(STATIONS,protocols,strict=True)]
    complete=all(r is not None and r["complete"] for r in station_rows)
    row=dict(role=role,protocol_by_station=dict(zip(STATIONS,protocols)),complete=complete)
    if not complete:
        return dict(**row,dwell_failures=None,max_position_m=None,max_angle_rad=None)
    # select() consumes the worst station's count, as both stations have two assigned phases.
    return dict(**row,dwell_failures=max(r["dwell_failures"] for r in station_rows),
                total_dwell_failures=sum(r["dwell_failures"] for r in station_rows),
                max_position_m=max(r["max_position_m"] for r in station_rows),
                max_angle_rad=max(r["max_angle_rad"] for r in station_rows))


def comparison(options):
    shared=[r for r in options if len(set(r["protocol_by_station"].values()))==1]
    best_shared,best_specific=select(shared),select(options)
    difference=None
    if best_shared and best_specific:
        a,b=best_shared[0],best_specific[0]
        difference={k:a[k]-b[k] for k in ("dwell_failures","max_position_m","max_angle_rad")}
    return dict(shared=best_shared,station_specific=best_specific,shared_minus_station_specific=difference,
                shared_complete=sum(r["complete"] for r in shared),shared_assigned=len(shared),
                station_specific_complete=sum(r["complete"] for r in options),station_specific_assigned=len(options))


def evaluate(tables):
    if set(tables)!=set(STATIONS):
        raise ValueError("Expected two development stations")
    index={}
    for task,rows in tables.items():
        for row in rows:
            key=(task,row["role"],row["protocol"])
            if key in index or key[1] not in ROLES or key[2] not in PROTOCOLS:
                raise ValueError("Unknown or duplicate station option")
            index[key]=row
    options=[score(role,pair,index) for role in ROLES for pair in product(PROTOCOLS,repeat=2)]
    return dict(by_arm={role:comparison([r for r in options if r["role"]==role]) for role in ROLES},
                overall=comparison(options),options=options)


def study():
    archive=frozen("embodiment-fixture-station-selection-v1.json",SOURCE_SHA)
    if archive["split"]!="development" or archive["matrix_sha256"]!=MATRIX_SHA:
        raise ValueError("Unexpected station comparison")
    return dict(schema="daedalus.fixture_shared_controller.v1",station_selection_sha256=SOURCE_SHA,
                matrix_sha256=MATRIX_SHA,split="development",**evaluate(archive["station_tables"]),
                rule="One arm across both development stations. Minimize worst station dwell failures across "
                     "two origins, then maximum final position norm and then maximum final angle across stations "
                     "and origins. A shared protocol is a permitted station-specific assignment. Preserve all exact ties.",
                scope="Retrospective optimization on the same two stations, all observed protocols and no "
                      "unseen station evaluation. Missing or incomplete station options are unassessed.",
                included_in_policy_scores=False)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
