"""Two prespecified opposite shoulder/elbow folds between the pinned preparation endpoints."""
import json
import numpy as np
from . import embodiment_arch_residual_preparation as straight

SHA = "3b6a2faae88e64786c8d7780c1fcba40736467990de5e6d39d1843b805a52a68"
ARCHIVE = straight.ARCHIVE.with_name("embodiment-arch-preparation-waypoints-v1.json")
OFFSETS = {"shoulder_up_elbow_down": (.25, -.25), "shoulder_down_elbow_up": (-.25, .25)}


def summarize(rows):
    failures = [r["index"] for r in rows if not all(r["checks"].values())]
    return dict(initial_failure=0 in failures, failed_indices=failures,
                interior_failed_indices=[i for i in failures if 0 < i < len(rows)-1],
                sampled_pass=not failures, failure_by_check={
                    k: [r["index"] for r in rows if not r["checks"][k]] for k in rows[0]["checks"]})


def audit():
    parent = straight.parent
    physics = parent.prior.physics
    source = parent.prior.source.pinned(straight.ARCHIVE, SHA)
    morph = parent.prior.source.pinned(parent.ARCHIVE, straight.SHA)
    if source["source_sha256"] != straight.SHA or source["task"] != morph["task"] or source["intervals"] != 32:
        raise ValueError("Mismatched parent preparation evidence")
    cases = {}
    for name, control in source["cases"].items():
        design = morph["cases"][name]
        arm = parent.bc._changed_forearm_length(parent.bc.build_arm(), design["forearm_change_m"])
        if parent.bc._digest(arm.model_dump(mode="json")) != control["design_sha256"]:
            raise ValueError("Mismatched preparation design")
        joints = [j.name for j in arm.actuated_joints()]
        shoulder, elbow = joints.index("j2_shoulder"), joints.index("j3_elbow")
        section = physics.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
        measure = physics.schedule.stock_evaluator(arm)
        baseline = control["rows"]
        start, end = (np.array(r["q_rad"]) for r in (baseline[0], baseline[-1]))
        candidates = {}
        for label, offsets in OFFSETS.items():
            via = (start + end)/2
            via[[shoulder, elbow]] += offsets
            rows = []
            for i in range(33):
                if i in (0, 32):
                    rows.append(baseline[i])
                    continue
                a, b, f = (start, via, i/16) if i <= 16 else (via, end, (i-16)/16)
                q = (1-f)*a + f*b
                load = physics.gravity.static_at(arm, section, elbow, q, source["payload_kg"])
                pairs = measure(dict(tick=i, q_rad=q.tolist()))["pairs"]
                checks = straight.preparation.checks(arm, q, load, pairs, source["limits"])
                rows.append(dict(index=i, fraction=i/32, q_rad=q.tolist(), load=load, checks=checks,
                                 pair_count=len(pairs), min_gap_mm=min(p["distance_mm"] for p in pairs),
                                 stock_sha256=parent.bc._digest(pairs),
                                 failed_pairs=[p for p in pairs if p["status"] != "positive_gap"]))
            candidates[label] = dict(offsets_rad=list(offsets), via_rad=via.tolist(), rows=rows, **summarize(rows))
        cases[name] = dict(design_sha256=control["design_sha256"], selected_target=control["selected"],
                           straight=summarize(baseline), candidates=candidates,
                           qualifying=[label for label, r in candidates.items() if r["sampled_pass"]])
    return dict(schema="daedalus.arch_preparation_waypoints.v1", source_sha256=SHA,
                morphology_sha256=straight.SHA, intervals_per_leg=16, cases=cases, **{
                    k:source[k] for k in ("task","policy_sha256","limits","payload_kg","rest_fixture_sha256")})


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
