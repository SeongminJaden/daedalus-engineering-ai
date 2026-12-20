"""Query the finite development evidence for the frozen retimed wall schedule."""
import argparse
from collections import Counter
from itertools import product
import json

from . import embodiment_wall_profile_schedule_midpoint as midpoint

ref = midpoint.upper.bias.prior.ref
STATIONS = ("panel_rows-01", "panel_rows-02")
WALLS = (5.94, 5.96, 5.98)
ASSIGNMENTS = ("matched", "torque_only")
PHASES = (0., .5)
KEYS = ("station", "wall_mm", "assignment", "velocity_phase")
SOURCES = {
    "schedule":"f4ddfb18e454b57d8dd7aa57ff263a60549807ca804c49e62696290e23fd42db",
    "schedule-matrix":"2674a20d744823ca18ad4ddbf736341ae390730082a96acb64803ac6d475a94a",
    "schedule-transfer":"dd7c00de437db5764b1cc5deadfc9acfc0e276448c124147437e7aaf239f361a",
    "schedule-stations":"6de9028cf1a6e67cc7b31fd9541df1ef8eda4ef07b10bc2fcd8fdf3e50d76b15",
    "schedule-upper":"16f58f0c6effb85f4b1330eaaf9096d1232ee0e1752148d4415c06006dba75a0",
    "schedule-midpoint":"e1a99c50ddef9a3f5c68c69da8b47b2fbc2aa592c55b47ba76b1d4926b36ae7c",
}
LIMITS = ("nominal_nm_rad","required_margin_nm_rad","loss_fraction","tracking_cap_m","displacement_limit_m","mass_cap_kg")


def source_trials(tag, data):
    if tag == "schedule-matrix":
        return [(r,r["trial"],"station01_followup") for r in data["new_trials"]]
    if tag == "schedule-stations":
        return [(r,r["trials"]["retimed"],"station_transfer") for r in data["cases"]]
    role = {"schedule":"selection_replay","schedule-transfer":"station_transfer",
            "schedule-upper":"wall_transfer","schedule-midpoint":"wall_transfer"}[tag]
    return [(r,r["trial"],role) for r in data["cases"]]


def study():
    records = {}
    sources = {}
    for key in product(STATIONS,WALLS,ASSIGNMENTS,PHASES):
        records[key] = dict(zip(KEYS,key),status="unknown",evidence_role="unsampled",metrics=None,
                            failure_reasons=None,source_file=None,source_sha256=None)
    for tag,sha in SOURCES.items():
        filename = f"embodiment-wall-profile-{tag}-v1.json"
        data = ref.frozen(filename,sha)
        sources[filename] = sha
        if tag == "schedule":
            fractions = data["selected"]["fractions"]
            limits = {k:data[k] for k in LIMITS}
            limits_sha = data["source_sha256"]["limits"]
            limits_file = "embodiment-wall-lower-endpoint-v1.json"
            control = ref.frozen(limits_file,limits_sha)
            sources[limits_file] = limits_sha
        vector = (data["selected"]["fractions"] if tag=="schedule" else
                  data["fractions"]["retimed"] if tag=="schedule-stations" else data["fractions"])
        if data["split"]!="development" or vector!=fractions or any(data[k]!=v for k,v in limits.items()):
            raise ValueError("Mismatched limits, schedule or split")
        for row,trial,role in source_trials(tag,data):
            wall = data.get("physical_wall_mm",data.get("actual_wall_mm"))
            key = (data["task_id"],wall,row["assignment"],row["velocity_phase"])
            record = records[key]
            if record["source_file"] is not None:
                raise ValueError("Duplicate primary replay for evidence cell")
            score = midpoint.upper.matrix.phase.prior.factorial.pair.prior.matrix.cell(
                0 if row["assignment"]=="matched" else -20,trial,control)
            values = midpoint.metrics(trial)
            record.update(status="pass" if score["passed"] else "fail",evidence_role=role,
                          metrics=values,failure_reasons=score["failure_reasons"],source_file=filename,source_sha256=sha)
    counts = Counter(r["status"] for r in records.values())
    return dict(schema="daedalus.wall_profile_evidence.v1",split="development",fractions=fractions,limits=limits,
                sources=sources,counts={k:counts[k] for k in ("pass","fail","unknown")},records=list(records.values()),
                scope="Rigid simulations and sampled one-way structural estimates. Exact sampled conditions only. "
                      "Selection replays evaluated the nominated schedule. Other recorded conditions reused the frozen schedule.")


def query(evidence,station,wall_mm,assignment,velocity_phase):
    key=(station,wall_mm,assignment,velocity_phase)
    if any(v not in domain for v,domain in zip(key,(STATIONS,WALLS,ASSIGNMENTS,PHASES),strict=True)):
        raise ValueError("Query outside the declared 24-cell grid")
    row,=(r for r in evidence["records"] if tuple(r[k] for k in KEYS)==key)
    return row


def cli(build=study, description=__doc__):
    parser=argparse.ArgumentParser(description=description)
    parser.add_argument("--station",choices=STATIONS)
    parser.add_argument("--wall-mm",type=float,choices=WALLS)
    parser.add_argument("--assignment",choices=ASSIGNMENTS)
    parser.add_argument("--velocity-phase",type=float,choices=PHASES)
    args=parser.parse_args()
    fields=[getattr(args,k) for k in KEYS]
    if any(v is None for v in fields) and any(v is not None for v in fields):
        parser.error("Specify all four coordinates or omit all four")
    report=build()
    print(json.dumps(report if fields[0] is None else query(report,*fields),indent=2,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    cli()
