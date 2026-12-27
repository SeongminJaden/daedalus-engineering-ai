"""Retrospective minimum-mass selection over two registered fixtures and two resets."""
from . import embodiment_reset_fixture_contrasts as contrasts

split = contrasts.split
BRIDGE = ("embodiment-reset-fixture-contrasts-v1.json",
          "1647b830b0567d08bc2efb1fac8b40c9f1c8189ae8d8ab33045c6d9b9b7ecde3")
CONTROL = ("embodiment-original-reset-relay-v1.json",
           "2f7e10b32d537396389feafc7b1394c6611536d7a8f163b24886c5c2fc66b9be")
CELLS = ("original_indicator", "yaw_indicator", "original_relay", "yaw_relay")
CONTEXTS = dict(registered=split.BASE, stress_reserve=dict(split.BASE, stress_pa=91700.),
                combined_reserve=dict(split.BASE, stress_pa=91700., requested_nm=3.59))


def assemble(dev, bridge, control):
    if (control["sources"].get(BRIDGE[0]) != BRIDGE[1] or bridge["sources"].get(contrasts.MATCHED[0]) != contrasts.MATCHED[1]
            or control["goal_m"] != bridge["goals_m"]["relay"] or bridge["ticks"] != 64
            or bridge["rates_hz"] != [32,256] or bridge["payload_kg"] != dev["task"]["payload_kg"]
            or any(set(rows) != {"3.60","3.66"} for rows in (dev["rows"], bridge["rows"], control["rows"]))):
        raise ValueError("Unmatched comparison protocol")
    arms = {}
    seen = set()
    for wall, b in bridge["rows"].items():
        orig = dev["rows"][wall]
        added = control["rows"][wall]
        row = added["result"]
        reg = added["registration"]
        p = reg["body"]
        if (split.digest(p) != reg["sha256"] or p["ticks"] != 64 or p["rates_hz"] != bridge["rates_hz"]
                or p["payload_kg"] != bridge["payload_kg"] or p["model_sha256"] != dev["task"]["policy_sha256"]
                or row["start"] != dict(identity=b["identity"],release_sha256=orig["release"])
                or b["identity"] != orig["identity"] or orig["task_trace"] != b["original_indicator"]["trace_sha256"]
                or p["starts"] != [row["start"]]):
            raise ValueError("Incompatible release or design lineage")
        a = row["assessment"]
        trace = row["run"]
        if trace is not None and (split.digest(trace["trace"]) != a["trace_sha256"] or
                trace["ticks"] != 64 or a["goal_m"] != control["goal_m"]):
            raise ValueError("Incompatible relay trace")
        original_relay = dict(metrics=a["metrics"] or {}, physical_passed=a["passed"],trace_sha256=a["trace_sha256"],
                              release_sha256=orig["release"])
        cells = {c:(original_relay if c=="original_relay" else b[c]) for c in CELLS}
        if (cells["yaw_indicator"]["release_sha256"] != cells["yaw_relay"]["release_sha256"]
                or cells["yaw_relay"]["release_sha256"] == orig["release"]):
            raise ValueError("Shared or mismatched release")
        for cell in cells.values():
            h = cell["trace_sha256"]
            if h and h in seen:
                raise ValueError("Duplicate motion evidence")
            if h:
                seen.add(h)
        arms[wall] = dict(identity=b["identity"],cells=cells)
    return arms


def assess(arms, caps):
    reports = {}
    for wall, arm in arms.items():
        rows = {}
        for name in CELLS:
            cell = arm["cells"].get(name) or {}
            trace = cell.get("trace_sha256")
            metrics = dict(cell.get("metrics") or {}, mass_kg=arm["identity"]["mass_kg"], task_s=2. if trace else None)
            evidence = dict(action="issued" if trace else None, passed=cell.get("physical_passed"),task_trace=trace,
                            metrics=metrics)
            rows[name] = dict(**split.verdict(evidence,caps),trace_sha256=trace,release_sha256=cell.get("release_sha256"))
        statuses = {r["status"] for r in rows.values()}
        status = "ineligible" if "ineligible" in statuses else "eligible" if statuses=={"eligible"} else "unknown"
        reports[wall] = dict(status=status,cells=rows,observed=sum(bool(r["trace_sha256"]) for r in rows.values()))
    feasible = sorted((w for w,r in reports.items() if r["status"]=="eligible"),key=lambda w:(arms[w]["identity"]["mass_kg"],w))
    return dict(caps=caps,designs=reports,feasible=feasible,selected=next(iter(feasible),None))


def audit(root=split.io.choice.ROOT):
    matched = split.io.read(root,contrasts.MATCHED)
    dev = matched["comparison"]["development"]
    seals = {k:split.seal(dev,caps) for k,caps in CONTEXTS.items()}
    for k, old in (("registered","registered"),("combined_reserve","stress_torque_reserve")):
        if seals[k] != matched["comparison"]["receipts"][old]:
            raise ValueError("Changed historical choice")
    bridge,control = [split.io.read(root,ref) for ref in (BRIDGE,CONTROL)]
    arms = assemble(dev,bridge,control)
    scenarios = {}
    for name,receipt in seals.items():
        robust = assess(arms,receipt["body"]["caps"])
        chosen = receipt["body"]["selected"]
        scores = robust["designs"][chosen]["cells"] if chosen is not None else {}
        scenarios[name] = dict(indicator_receipt=receipt, remaining_cell_scores={c:scores.get(c) for c in CELLS[1:]},
                               four_cell_decision=robust)
    return dict(schema="daedalus.four_cell_choice.v1",sources=dict((contrasts.MATCHED,BRIDGE,CONTROL)),
                identity={w:a["identity"] for w,a in arms.items()},scenarios=scenarios,full_batch_duty=None,
                scope="Synthetic 150 g, 64 ticks per task. Minimum mass with inclusive caps and all registered gates. "
                      "Selection on all four reused cells is retrospective. Indicator-only receipts are scored on "
                      "three other archived cells; those cells share either a fixture or commissioning release with another cell.")


if __name__=="__main__":
    print(split.io.choice.encoded(audit()),end="")
