"""Select a schedule for the recorded 23-turn weak plant using hash-pinned simulation evidence."""
import argparse
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "docs" / "physical_ai"
SHORT = ("embodiment-grating-robust-feedback-v1.json",
         "85fda39daabc58dbb915d4aedb5e53c810bbfbd51a698120ea5fbfb5b5824748")
LONG = ("embodiment-grating-spring-retime-v1.json",
        "d08ec17ef8d32e81525eb8313f5119a81c03f18fdfa10549a940d8a8ea66f46d")
GATES = set("completed displacement mass requested stock stress terminal_joint terminal_speed tracking unclipped".split())


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()


def read(root, source):
    raw = (root / source[0]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != source[1]:
        raise ValueError("Archive digest mismatch")
    return json.loads(raw)


def evidence(root=ROOT):
    short, long = (read(root, source) for source in (SHORT,LONG))
    if (long["sources"].get(SHORT[0]) != SHORT[1] or long["rates_hz"] != [32,256]
            or [long["old_ticks"],long["new_ticks"]] != [64,80] or long["payload_kg"] != .15
            or any(short[k] != long[k] for k in ("candidate","goal_m","spring","caps","limits","plant_factor"))
            or long["spring"]["active_turns"] != 23 or long["plant_factor"] != .95):
        raise ValueError("Incompatible task or controller/plant protocol")
    rows = {64:[],80:[]}
    for a,b in zip(short["cases"],long["cases"],strict=True):
        x,y = a["run"],b["run"]
        if (a["donor"] != b["donor"] or b["baseline_trace_sha256"] != x["trace_sha256"]
                or x["trace"][0] != y["trace"][0]
                or x["trace"][-1]["reference_q_rad"] != y["trace"][-1]["reference_q_rad"]
                or b["baseline"]["checks"] != x["checks"]):
            raise ValueError("Incompatible donor, controller, endpoint or baseline")
        for ticks, run in ((64,x),(80,y)):
            trace = run["trace"]
            if digest(trace) != run["trace_sha256"] or (run["checks"]["completed"] and
                    [r["tick"] for r in trace] != list(range(ticks+1))):
                raise ValueError("Trace coverage or digest mismatch")
            rows[ticks].append(dict(donor=a["donor"]["release_sha256"],checks=run["checks"],
                    trace_sha256=run["trace_sha256"],peak_requested_nm=run["peak_requested_nm"],
                    terminal_error_m=run["terminal_error_m"],peak_stress_pa=run["peak_stress_pa"]))
    donors = [r["donor"] for r in rows[64]]
    if len(set(donors)) != 2 or len(donors) != 2:
        raise ValueError("Expected two distinct registered donors")
    return dict(donors=donors,rows=rows,sources=dict((SHORT,LONG)),caps=short["caps"],limits=short["limits"],
                plant_factor=short["plant_factor"],payload_kg=long["payload_kg"],goal_m=short["goal_m"],
                candidate=short["candidate"],spring=short["spring"])


def select(data, deadline_s):
    if isinstance(deadline_s,bool) or not math.isfinite(deadline_s) or deadline_s <= 0:
        raise ValueError("Deadline must be finite and positive")
    options = []
    for ticks in (64,80):
        rows = data["rows"].get(ticks,[])
        donors = [r["donor"] for r in rows]
        if len(set(donors)) != len(rows) or set(donors)-set(data["donors"]):
            raise ValueError("Duplicate or unexpected donor")
        missing = sorted(set(data["donors"])-set(donors))
        failures = {r["donor"]:sorted(k for k in GATES if r["checks"].get(k) is False) for r in rows}
        unknown = {r["donor"]:sorted(k for k in GATES if type(r["checks"].get(k)) is not bool) for r in rows}
        simulation = "failed" if any(failures.values()) else "unknown" if missing or any(unknown.values()) else "passed"
        options.append(dict(ticks=ticks, duration_s=ticks/32, deadline_pass=ticks/32<=deadline_s,
                            simulation=simulation,missing_donors=missing,failed_gates=failures,unknown_gates=unknown))
    selected = next((o["ticks"] for o in options if o["deadline_pass"] and o["simulation"]=="passed"),None)
    return dict(deadline_s=deadline_s, selected_ticks=selected, options=options)


def report(deadlines):
    data = evidence()
    return dict(schema="daedalus.grating_schedule_choice.v1", evidence=data,
                decisions=[select(data,d) for d in deadlines],
                scope="Fastest observed fully passing schedule across both prescribed donor starts. "
                "Reused ideal weak-plant simulations; other rates, durations, installations and hardware unassessed.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deadline", type=float, action="append")
    print(json.dumps(report(parser.parse_args().deadline or [2.,2.49,2.5]),sort_keys=True,indent=2,allow_nan=False))
