"""One 130 mm base-section replay between the two archived timed arch controls."""
import json
from . import embodiment_arch_base_dynamic as prior

SOURCE = ("embodiment-arch-base-dynamic-v1.json","0a866eeed57c6578e97663fd551a8b89e5ed9316281fe8825e12e6ea5767e042")


def trend(values):
    if any(v is None for v in values):
        return "unassessed"
    if len(set(values)) == 1:
        return "constant"
    if list(values) == sorted(values):
        return "nondecreasing"
    if list(values) == sorted(values,reverse=True):
        return "nonincreasing"
    return "nonmonotonic"


def study():
    wall = prior.wall
    prev = wall.previous
    load = prev.family.base.retime.policy.segments.load
    bc = prev.family.bc
    source = load(*SOURCE)
    parent = load(*wall.SOURCE)
    history = load(*prev.lineage.SOURCE)
    original = bc._changed_forearm_length(bc.build_arm(),.02)
    candidate = original.model_copy(deep=True)
    candidate.link("base_column").genome.section.outer_height_m = .130
    variant = source["variant"]
    group, = (g for g in history["groups"] if g["source_record_id"] == source["lineage"]["source_record_id"])
    targets = group["variants"][variant]
    ref = parent["variants"][variant]
    if (source["runs"][0]["design_sha256"] != bc._digest(original.model_dump(mode="json"))
            or source["lineage"]["contract_sha256"] != bc._digest(prev.adapter.contract())
            or source["calls_sha256"] != bc._digest(ref["calls"]) or targets["target_sha256"] != source["targets_sha256"]
            or source["segment_s"] != ref["segment_s"] or source["initial_q_rad"] != targets["rows"][0]["retained_q_rad"]
            or source["initial_qd_rad_s"] != [0.]*6):
        raise ValueError("Frozen design, checkpoint, start or schedule differs")
    wall.verify_pair(original,candidate,targets["rows"],ref)
    result = prev.dynamics.simulate(candidate, dict(rows=targets["rows"]), source["segment_s"],0.)
    lower,upper = source["runs"]
    mid = dict(height_mm=130., design_sha256=bc._digest(candidate.model_dump(mode="json")),
               **prior.summarize(result,lower["sites"][-1]["time_s"]))
    command_times = [c["time_s"] for c in mid["commands"]]
    for control in (lower,upper):
        baseline = [c["time_s"] for c in control["commands"]]
        if (command_times != baseline[:len(command_times)] or (not mid["failure"] and baseline != command_times)
                or [s["time_s"] for s in mid["sites"]] != [s["time_s"] for s in control["sites"]]):
            raise ValueError("Clock parity failed")
    runs = [lower,mid,upper]
    axes = {k:[r[k][0] for r in runs] for k in ("peak_abs_applied_nm","time_weighted_rms_applied_nm")}
    for i in range(len(mid["sites"])):
        axes[f"site_{i}_error_m"] = [r["sites"][i]["error_m"] for r in runs]
    return dict(schema="daedalus.arch_base_dynamic_mid.v1", sources=dict([SOURCE,wall.SOURCE,prev.lineage.SOURCE]),
                lineage=source["lineage"], source_rows_sha256=source["source_rows_sha256"],calls_sha256=source["calls_sha256"],
                targets_sha256=source["targets_sha256"],segment_s=source["segment_s"], joint_names=source["joint_names"],
                initial_q_rad=source["initial_q_rad"],initial_qd_rad_s=source["initial_qd_rad_s"],midpoint_run=mid,
                tested_heights_mm=[r["height_mm"] for r in runs],
                comparisons={k:dict(values=v,order=trend(v)) for k,v in axes.items()},
                deadline_passes=[[s["passes"] for s in r["sites"]] for r in runs],
                scope="Only the 130 mm geometry was simulated; archived endpoint controls. Single synthetic route "
                      "and plant rate. Ordered samples do not certify behavior between heights, actuator capacity "
                      "or hardware tracking.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
