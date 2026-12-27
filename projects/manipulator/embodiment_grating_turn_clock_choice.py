"""Joint selection over observed weak-spring schedules at a caller deadline."""
import argparse
import json
import math
from . import embodiment_grating_schedule_choice as clocks

WEAK = ("embodiment-grating-spring-mismatch-v1.json",
        "ddbfd945b2bb0bc993e5030b221848d5b2ea5f5d3e2b42d237d357bd1f0f6c67")
CONTROL = ("embodiment-grating-spring-feedback-v1.json",
           "1059a1aad6ab6f9a5e0bd6d67c4a2b169f55fc5b013499a87931b3151e736617")


def evidence(root=clocks.ROOT):
    data = clocks.evidence(root)
    weak, control, short = (clocks.read(root, source) for source in (WEAK, CONTROL, clocks.SHORT))
    if (weak["sources"].get(CONTROL[0]) != CONTROL[1] or short["sources"].get(CONTROL[0]) != CONTROL[1]
            or any(weak[k] != short[k] or weak[k] != control[k] for k in ("goal_m","candidate","caps"))
            or short["limits"] != control["limits"] or control["spring"] != dict(short["spring"],active_turns=24)
            or weak["plant_rate_factor"] != data["plant_factor"] or not math.isclose(
                24*weak["nominal_rate_n_m"],23*short["nominal_rate_n_m"],rel_tol=1e-14)):
        raise ValueError("Incompatible task, design or spring protocol")
    older = []
    for case, base, newer in zip(weak["cases"], control["cases"], short["cases"],strict=True):
        run = case["run"]
        trace = run["trace"]
        other = newer["run"]["trace"]
        if (case["donor"] != base["donor"] or case["donor"] != newer["donor"]
                or case["nominal_trace_sha256"] != base["run"]["trace_sha256"]
                or clocks.digest(trace) != run["trace_sha256"] or
                [r["tick"] for r in trace] != list(range(65))
                or any(trace[0][k] != other[0][k] for k in ("q_rad","qd_rad_s","reference_q_rad"))
                or any(r["reference_q_rad"] != s["reference_q_rad"] or r["time_s"] != s["time_s"]
                       for r,s in zip(trace,other,strict=True))
                or trace[0]["command"] != base["run"]["trace"][0]["command"]):
            raise ValueError("Incompatible donor, command, reference or trace")
        older.append(dict(donor=case["donor"]["release_sha256"],checks=run["checks"],
                          trace_sha256=run["trace_sha256"],peak_requested_nm=run["peak_requested_nm"],
                          terminal_error_m=run["terminal_error_m"],peak_stress_pa=run["peak_stress_pa"]))
    newer_rows = data.pop("rows")
    data.pop("spring")
    data.update(sources=dict((*data["sources"].items(),WEAK,CONTROL)),rows={23:newer_rows,24:{64:older}},
                designs=[dict(spring=doc["spring"],nominal_rate_n_m=k,plant_rate_n_m=k*data["plant_factor"])
                         for doc,k in ((short,short["nominal_rate_n_m"]),(control,weak["nominal_rate_n_m"]))])
    return data


def select(data, deadline_s):
    options = []
    for turns in (23,24):
        cells = clocks.select(dict(rows=data["rows"].get(turns,{}),donors=data["donors"]),deadline_s)
        options.extend(dict(o,active_turns=turns) for o in cells["options"])
    eligible = [(o["ticks"],o["active_turns"]) for o in options if o["simulation"]=="passed" and o["deadline_pass"]]
    picked = None
    if eligible:
        ticks,turns = min(eligible)
        picked = dict(active_turns=turns,ticks=ticks)
    return dict(deadline_s=deadline_s,selected=picked,options=options)


def report(deadlines):
    data = evidence()
    return dict(schema="daedalus.grating_turn_clock_choice.v1", evidence=data,
                decisions=[select(data,d) for d in deadlines],
                scope="Fastest observed schedule passing every registered gate on both shared donor starts. "
                "Equal-duration ties use fewer active turns. 24 turns at 80 ticks is unassessed. "
                "Both ideal plants use 95% of their own nominal spring rate, with nominal controller compensation. "
                "Installed hardware, commissioning and other rates or clocks are unassessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--deadline",type=float,action="append")
    print(json.dumps(report(parser.parse_args().deadline or [2.,2.5]),sort_keys=True,indent=2,allow_nan=False))
