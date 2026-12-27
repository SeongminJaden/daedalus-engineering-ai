"""Retrospective two-task feasibility of independently commissioned AK80 sections."""
import json
from . import embodiment_ak80_drain_section_pair as pair

fmt = pair.panel.fmt
SECTIONS = {"3.0_mm": pair.THIN, "3.5_mm": pair.THICK}
DRAIN = ("embodiment-ak80-drain-section-pair-v1.json",
         "8c26aea5b570495bdcb1673477348120bfe18d2016e39ba81c16354daed3a62c")


def observe(case, release):
    static = {phase: case[phase]["load"]["stress_pa"] for phase in ("start_static", "target_static")}
    row = dict(status=case["status"], static_stress_pa=static, failed_gates=[],
               dynamic=None, trace_sha256=None, release_sha256=fmt.digest(release))
    failures = [f"{phase}.{k}" for phase in static for k,v in case[phase]["checks"].items() if not v]
    if case["status"] == "withheld_static":
        if not failures or case["run"] is not None or case["checks"] is not None:
            raise ValueError("Inconsistent static withholding")
        row["failed_gates"] = failures
        return row
    checks, run = case["checks"], case["run"]
    if failures or not run or set(checks or {}) != pair.panel.GATES or any(type(v) is not bool for v in checks.values()):
        raise ValueError("Missing physical evidence")
    if case["status"] != ("passed" if all(checks.values()) else "failed"):
        raise ValueError("Inconsistent task verdict")
    pair.panel.verify_trace(run, release)
    row.update(trace_sha256=run["trace_sha256"], failed_gates=[k for k,v in checks.items() if not v],
               dynamic=dict(torque_nm=run["peak_requested_nm"], stress_pa=run["stress_pa"],
                            error_m=run["trace"][-1]["error_m"], min_gap_mm=run["min_gap_mm"]))
    return row


def choose(mandatory, evidence, masses):
    if not mandatory or len(mandatory) != len(set(mandatory)) or set(mandatory) - {"encoder", "drain"}:
        raise ValueError("Invalid mandatory tasks")
    states, eligible = {}, []
    for name in SECTIONS:
        states[name] = {task:evidence.get(task, {}).get(name, {}).get("status", "unknown") for task in mandatory}
        if all(status == "passed" for status in states[name].values()):
            eligible.append((masses[name], name))
    return dict(mandatory=list(mandatory), states=states, selected=min(eligible)[1] if eligible else None,
                evidence_sha256=fmt.digest({k:evidence.get(k, {}) for k in mandatory}))


def encoder_only(root):
    docs = {s:fmt.read(root, *ref) for s,ref in SECTIONS.items()}
    pair.verify_pair(*docs.values())
    masses = {s:d["plan"]["design"]["mass_kg"] for s,d in docs.items()}
    rows = {s:observe(d, d["release"]) for s,d in docs.items()}
    choice = choose(("encoder",), {"encoder":rows}, masses)
    return docs, masses, rows, choice


def report(root=fmt.ROOT):
    docs, masses, encoder, fixed = encoder_only(root)
    seal = fmt.digest(fixed)
    transfer = fmt.read(root, *DRAIN)
    plan = transfer["plan"]
    if fmt.digest(plan) != transfer["plan_sha256"] or any(plan["sources"].get(n) != h for n,h in SECTIONS.values()):
        raise ValueError("Changed drain protocol")
    drain = {}
    for name, doc in docs.items():
        case = transfer["cases"][name]
        p, reg = doc["plan"], case["plan"]
        if (fmt.digest(reg) != case["plan_sha256"] or reg["design"] != p["design"]
                or reg["model"] != p["policy_sha256"] or reg["ticks"] != p["clock_ticks"][-1]
                or any(reg[k] != p[k] for k in ("limits", "caps", "rates_hz", "payload_kg"))
                or reg["hold_trace"] != doc["commissioning"]["hold"]["run"]["trace_sha256"]
                or case["start"] != doc["release"]):
            raise ValueError("Mismatched task or release")
        drain[name] = observe(case, doc["release"])
    evidence = dict(encoder=encoder, drain=drain)
    return dict(schema="daedalus.ak80_multitask_sections.v1", sources=dict((*SECTIONS.values(), DRAIN)),
                design_mass_kg=masses, rows=evidence, caps=plan["caps"], encoder_choice=fixed,
                encoder_choice_sha256=seal, frozen_transfer=drain.get(fixed["selected"]),
                drain_only=choose(("drain",), evidence, masses),
                mandatory_pair=choose(("encoder","drain"), evidence, masses),
                scope="Previously evaluated synthetic task groups sharing each arm's commissioning release. "
                      "Each task restarts there. No sequential route, new simulations or independent validation.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
