"""Sample a fixed joint-linear preparation from the documented matched-start servo rest state."""
import hashlib
import json

import numpy as np

from . import embodiment_arch_residual_morphology as parent
from . import embodiment_joint_demo_ik_servo as servo
from . import embodiment_shelf_clone_preparation as preparation

SHA = "1d294f2cec7c359b3375d522ac425b6b5b72c89b1afe244b0e20112da2fcc2b1"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-arch-residual-preparation-v1.json")
INTERVALS = 32


def audit():
    source = parent.prior.source.pinned(parent.ARCHIVE, SHA)
    fixture = servo.source.fixture()
    digest = hashlib.sha256(json.dumps(fixture, sort_keys=True, indent=2).encode()).hexdigest()
    if digest != servo.static.SOURCE_SHA or source["cases"]["nominal"]["design_sha256"] != fixture["reference_design_sha256"]:
        raise ValueError("Rest fixture or nominal geometry changed")
    initial = np.array(fixture["samples"][0]["q"])
    cases = {}
    for name, case in source["cases"].items():
        arm = parent.bc._changed_forearm_length(parent.bc.build_arm(), case["forearm_change_m"])
        design = parent.bc._digest(arm.model_dump(mode="json"))
        if design != case["design_sha256"] or fixture["joint_names"] != [j.name for j in arm.actuated_joints()]:
            raise ValueError("Mismatched design or joint order")
        selected, = [s for s in case["starts"] if s["name"] == case["selected"] and s["passes"]]
        target = np.array(selected["ik"]["retarget_q_rad"])
        first = case["rows"][0]["run"]["start"]
        if first["q_rad"] != target.tolist() or first["qd_rad_s"] != [0.]*6:
            raise ValueError("Target differs from archived policy initialization")
        section = parent.prior.physics.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
        elbow = next(i for i, j in enumerate(arm.actuated_joints()) if j.child == "forearm")
        measure = parent.prior.physics.schedule.stock_evaluator(arm)
        rows = []
        for i in range(INTERVALS + 1):
            f = i / INTERVALS
            q = (1-f)*initial + f*target
            load = parent.prior.physics.gravity.static_at(arm, section, elbow, q, source["payload_kg"])
            pairs = measure(dict(tick=i, q_rad=q.tolist()))["pairs"]
            flags = preparation.checks(arm, q, load, pairs, source["limits"])
            rows.append(dict(index=i, fraction=f, q_rad=q.tolist(), load=load, checks=flags,
                             failed_pairs=[p for p in pairs if p["status"] != "positive_gap"],
                             stock_sha256=parent.bc._digest(pairs), pair_count=len(pairs),
                             min_gap_mm=min(p["distance_mm"] for p in pairs)))
        if rows[-1]["load"] != selected["static"] or rows[-1]["stock_sha256"] != parent.bc._digest(selected["stock"]):
            raise ValueError("Preparation endpoint failed exact load or CAD parity")
        failed = [r["index"] for r in rows if not all(r["checks"].values())]
        cases[name] = dict(design_sha256=design, selected=case["selected"], rows=rows, failed_indices=failed,
                           sampled_pass=not failed, archived_task_pass=case["sequence_pass"])
    return dict(schema="daedalus.arch_residual_preparation.v1", source_sha256=SHA,
                rest_fixture_id=fixture["demo_id"], rest_fixture_sha256=digest, rest_fixture_split=fixture["split"],
                rest_sample=0, initial_q_rad=initial.tolist(), rest_qd_rad_s=[0.]*6,
                task=source["task"], policy_sha256=source["adapted_sha256"], intervals=INTERVALS,
                limits=source["limits"], payload_kg=source["payload_kg"], cases=cases)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
