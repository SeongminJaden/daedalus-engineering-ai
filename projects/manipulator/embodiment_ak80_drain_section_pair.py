"""Transfer two registered AK80 forearm sections to the fixed synthetic drain-collar datum."""
import json

from . import embodiment_connector_loaded_commission
from . import embodiment_ak70_drain_transfer as drain
from . import embodiment_encoder_deep_commission as deep
from . import embodiment_encoder_light_gauge_commission as light
from . import embodiment_encoder_drain_drive_panel as panel

THIN = ("embodiment-encoder-light-gauge-v1.json",
        "cb243430a7724a8297df1d4eb3799ddb1588d2f596c8d23354c53e869d7f6be2")
THICK = panel.PINS["ak80"]


def verify_pair(thin, thick):
    for doc, validator in ((thin, light), (thick, deep)):
        validator.validate_handoffs(doc)
        if doc["release"] is None or not doc["commissioning"]["hold"]["released"]:
            raise ValueError("Missing qualified commissioning release")
    a, b = thin["plan"], thick["plan"]
    shared = ("policy_sha256", "reset", "clock_ticks", "payload_kg", "goal_m", "limits", "caps", "rates_hz")
    if (any(a[k] != b[k] for k in shared)
            or any(a["design"][k] != b["design"][k] for k in ("drive", "inertia_kg_m2"))
            or a["parent_arm_sha256"] != b["design"]["arm_sha256"]
            or a["design"]["arm_sha256"] == b["design"]["arm_sha256"]):
        raise ValueError("Unmatched commissioning, control or section lineage")


def select(cases):
    eligible = []
    for name, case in cases.items():
        if case["status"] == "passed":
            if (not case["run"] or set(case["checks"] or {}) != panel.GATES
                    or any(value is not True for value in case["checks"].values())):
                raise ValueError("Missing passing physical evidence")
            panel.verify_trace(case["run"], case["start"])
            eligible.append((case["plan"]["design"]["mass_kg"], name))
    return min(eligible)[1] if eligible else None


def report():
    io = drain.enc.io
    thin, thick = map(io.pinned, (THIN, THICK))
    verify_pair(thin, thick)
    registration = dict(sources=dict((THIN, THICK, drain.DRAIN)), sections_mm=[light.SECTION, deep.SECTION],
                        policy_sha256=thin["plan"]["policy_sha256"], payload_kg=.1, ticks=64,
                        rates_hz=[32,256], caps=thin["plan"]["caps"], limits=thin["plan"]["limits"],
                        objective="Minimum design mass among independently released fully passing arms",
                        max_serial_trials=2, task="Previously registered drain-collar, reused transfer")
    seal = io.digest(registration)
    cases = {}
    for name, doc, source in (("3.0_mm", thin, THIN), ("3.5_mm", thick, THICK)):
        cases[name] = drain.execute(doc, doc["release"], source, expected_gates=panel.GATES)
    return dict(schema="daedalus.ak80_drain_section_pair.v1", plan=registration, plan_sha256=seal,
                cases=cases, selected=select(cases),
                scope="Same frozen policy and world target; each plant supplies its own achieved start and IK. "
                      "Retrospective synthetic positioning task. No contact or sensing model.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
