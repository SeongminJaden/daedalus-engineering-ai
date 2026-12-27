"""Joint section/drive choice on matched encoder and drain evidence."""
import json
import math
from . import embodiment_ak80_multitask_sections as sections

panel, fmt = sections.pair.panel, sections.fmt
PREVIOUS = ("embodiment-ak80-multitask-sections-v1.json",
            "668173f6e3cea9bec95e99d919a723b45e119400ff58e7d04d122bc313ff099e")
TASKS = ("encoder", "drain")


def choose(options, tasks, torque_cap_nm):
    if (not tasks or len(set(tasks)) != len(tasks) or set(tasks)-set(TASKS)
            or not math.isfinite(torque_cap_nm) or not 0 < torque_cap_nm <= 3.70):
        raise ValueError("Invalid task set or requested torque cap")
    results, eligible = {}, []
    for name, option in options.items():
        reasons, unknown = {}, []
        for task in tasks:
            row = option["evidence"].get(task)
            if row is None:
                unknown.append(task)
            elif row["status"] in ("failed", "withheld_static"):
                reasons[task] = row["failed_gates"]
            elif row["status"] == "passed" and row["dynamic"] is not None and row["trace_sha256"]:
                if row["dynamic"]["torque_nm"] > torque_cap_nm:
                    reasons[task] = ["requested_torque_cap"]
            else:
                unknown.append(task)
        status = "ineligible" if reasons else "unknown" if unknown or option["design"] is None else "eligible"
        if status == "eligible":
            eligible.append((option["design"]["mass_kg"], name))
        results[name] = dict(status=status, failures=reasons, missing_tasks=unknown)
    return dict(tasks=list(tasks), torque_cap_nm=torque_cap_nm, options=results,
                selected=min(eligible)[1] if eligible else None)


def report(root=fmt.ROOT):
    pinned = fmt.read(root, *PREVIOUS)
    if sections.report(root) != pinned:
        raise ValueError("Unable to reconstruct prior section decision")
    drive_panel = panel.export(root)
    ak70 = fmt.read(root, *panel.PINS["ak70"])
    drain = fmt.read(root, *panel.PINS["drain"])
    candidates = {}
    for key, source in sections.SECTIONS.items():
        doc = fmt.read(root, *source)
        candidates[f"ak80_{key}"] = dict(design=doc["plan"]["design"], section_mm=doc["plan"]["section_mm"],
                                         evidence={t:pinned["rows"][t][key] for t in TASKS})
    # Both studies include the exact same 3.5 mm AK80 encoder physical run.
    anchor, = [row for row in drive_panel["rows"] if (row["drive"],row["task"]) == ("ak80","encoder")]
    shared = candidates["ak80_3.5_mm"]["evidence"]["encoder"]
    section_runs = fmt.read(root, *sections.DRAIN)
    drain_control = section_runs["cases"]["3.5_mm"]["plan"]
    if (anchor["trace_sha256"] != shared["trace_sha256"] or anchor["release_sha256"] != shared["release_sha256"]
            or drain_control["registration_sha256"] != drain["plan"]["registration_sha256"]
            or drain_control["geometry"] != drain["plan"]["geometry"]
            or drive_panel["caps"] != pinned["caps"]):
        raise ValueError("Unmatched task registration or common encoder anchor")
    release = sections.pair.drain.release(ak70)
    rows = {task:sections.observe(doc, release) for task, doc in zip(TASKS,(ak70,drain),strict=True)}
    candidates["ak70_3.5_mm"] = dict(design=ak70["plan"]["design"], section_mm=drive_panel["section_mm"], evidence=rows)
    candidates["ak70_3.0_mm"] = dict(design=None, section_mm=[40,90,3.0], evidence={},
                                      scope="Uncommissioned combination in these sources")
    return dict(schema="daedalus.section_drive_task_choice.v1",
                sources=dict((PREVIOUS, sections.DRAIN, *sections.SECTIONS.values(), *panel.PINS.values())),
                options=candidates, original_caps=drive_panel["caps"], policy_sha256=drive_panel["policy_sha256"],
                load_kg=drive_panel["payload_kg"], goals_m=drive_panel["goals_m"],
                ticks=drive_panel["task_ticks"], rates_hz=drive_panel["rates_hz"],
                choices=[choose(candidates,TASKS,cap) for cap in (3.70,3.69)],
                scope="Minimum mass among verified options on both reused synthetic tasks. Each task starts "
                      "from its design's own commissioned release. No sequential handoff or inference of missing cells.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
