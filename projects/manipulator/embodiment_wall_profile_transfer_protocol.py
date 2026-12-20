"""Freeze the tolerance-selected forearm protocol and audit the existing fixture task lineage."""
import json
from itertools import product

from . import embodiment_wall_profile_tolerance as tolerance
from .embodiment_task_family import digest

single = tolerance.single
extra = tolerance.extra
MANIFEST = "embodiment-task-family-v1.json"
HISTORY = "embodiment-fixture-slots-v1.json"
QUALIFICATION = "embodiment-fixture-reserved-v1.json"
FEED = "embodiment-fixture-feedforward-v1.json"
HISTORY_SHA = "b2425daa586d1e74305876d2079b2d8147cab4865b76b1e9f8c57358e64686c5"
FEED_SHA = "84738de084342ed9751acbfe10230ec163d4aff4b9e380c3f201c9816d472266"


def audit(manifest, evidence, history):
    """Read task identities and historical assignments only. Missing history never proves non-use."""
    if history["manifest_sha256"] != extra.station.transfer.MANIFEST_SHA256 or history["split"] != "reserved":
        raise ValueError("Reserved history belongs to a different manifest or split")
    tasks = {r["task_id"]:r for r in manifest["tasks"]}
    if len(tasks) != len(manifest["tasks"]):
        raise ValueError("Duplicate task identity")
    used = {task_id:set() for task_id in tasks}
    development = set()
    for row in evidence["records"]:
        task_id = row["station"]
        if task_id not in tasks or tasks[task_id]["split"] != "development":
            raise ValueError("Development evidence crosses the declared split")
        if row["status"] != "unknown":
            development.add(task_id)
    if history["assigned"] != len(history["cases"]):
        raise ValueError("Incomplete historical assignment inventory")
    for case in history["cases"]:
        task_id = case["task_id"]
        role, phase = case["role"], case["common_velocity_phase"]
        if (task_id not in tasks or tasks[task_id]["split"] != "reserved"
                or case["task_sha256"] != tasks[task_id]["task_sha256"]
                or role not in manifest["designs"] or case["design_sha256"] != manifest["designs"][role]
                or phase not in single.grid.PHASES or (role, phase) in used[task_id]):
            raise ValueError("Invalid or duplicate historical assignment")
        used[task_id].add((role, phase))
    seen_lineages = {t["lineage"] for name,t in tasks.items() if name in development or used[name]}
    rows = []
    for name, t in tasks.items():
        if digest({k:v for k,v in t.items() if k != "task_sha256"}) != t["task_sha256"]:
            raise ValueError("Task digest mismatch")
        status = ("development_design_input" if name in development else
                  "previous_reserved_execution" if used[name] else
                  "previously_used_lineage" if t["lineage"] in seen_lineages else "prior_use_unknown")
        rows.append(dict(task_id=name, task_sha256=t["task_sha256"], lineage=t["lineage"], split=t["split"],
                         disposition=status, prior_reserved_assignments=len(used[name])))
    return dict(scope="The registered full-pose fixture_datum_transfer_v1 manifest and its local archives.",
                tasks=rows, eligible_unused_targets=[], status="no_verified_unused_target",
                next_requirement="Register an independently authored, unused fixture lineage with full poses, "
                                 "verify provenance and lack of prior use, and lock its targets before execution.")


def study():
    evidence, supplement = single.checkpoint(), extra.checkpoint()
    choice = tolerance.select(evidence, supplement=supplement)
    expected = [dict(nominal_wall_mm=5.96, tolerance_mm=.02)]
    if choice["status"] != "selected" or choice["selected_scenarios"] != expected:
        raise ValueError("Frozen offer selection changed")
    sources = {single.FILE:single.SHA, extra.PRIMARY:extra.PRIMARY_SHA, MANIFEST:supplement["source_sha256"][MANIFEST],
               HISTORY:HISTORY_SHA, FEED:FEED_SHA, extra.CONTROL:supplement["source_sha256"][extra.CONTROL]}
    load = single.grid.ref.frozen
    manifest = load(MANIFEST, sources[MANIFEST])
    history = load(HISTORY, HISTORY_SHA)
    sources[QUALIFICATION] = history["qualification_sha256"]
    qualification = load(QUALIFICATION, sources[QUALIFICATION])
    if qualification["manifest_sha256"] != sources[MANIFEST]:
        raise ValueError("Qualification manifest mismatch")
    feed = load(FEED, FEED_SHA)
    if feed["split"] != "development" or feed["manifest_sha256"] != sources[MANIFEST]:
        raise ValueError("Expected development command source")
    control = load(extra.CONTROL, sources[extra.CONTROL])
    candidate, = (c for c in choice["candidates"] if all(c[k] == v for k,v in expected[0].items()))
    ctrl = manifest["controller"]
    rules = {k:ctrl[k] for k in ("hz","plant_rk4_hz","predictor_rk4_hz","observation_delay_updates",
                                  "gain_kp","gain_kd","nominal_payload_kg","known_payload_center_tool_m",
                                  "estimation_intervals","position_step_rad","velocity_step_rad_s","estimator_position_phase")}
    rules.update(first_update_tick=49, cumulative_adoption_fractions=evidence["fractions"],
                 hold_mass_rule="Retain the early estimate throughout the stationary hold.",
                 command_generation="Nominal payload gravity-compensated knots and task-Jacobian Hermite slopes.",
                 physical_payload_kg_for_evaluator=manifest["evaluator_only"]["physical_payload_kg"])
    lock = dict(schema="daedalus.wall_profile_transfer_protocol.v1", source_sha256=sources,
                embodiment=dict(reference_candidate_sha256=manifest["designs"]["candidate"],
                                forearm_outer_width_height_mm=control["physical_section_mm"][:2],
                                **expected[0], nominal_forearm_mass_kg=candidate["nominal_forearm_mass_kg"]),
                controller=rules, reference_frame=manifest["frame"],
                qualification=manifest["qualification"], limits=evidence["limits"], output_torque_limits_nm=manifest["qualification"]["output_limits_nm"],
                scoring=dict(**manifest["scoring"], transfer_s=manifest["reference"]["transfer_s"],
                             hold_s=manifest["reference"]["hold_s"], required_plant_samples=768),
                evaluation_cells_per_target=[dict(physical_wall_mm=w, assignment=a, velocity_phase=p,
                    predictor_and_estimator_wall_mm=w if a=="matched" else round(w-.02,2), torque_wall_mm=w)
                    for w,a,p in product(single.grid.WALLS,single.grid.ASSIGNMENTS,single.grid.PHASES)],
                development_evidence=dict(selection_offers=[
                    dict(nominal_wall_mm=c["nominal_wall_mm"], tolerance_mm=c["tolerance_mm"], status=c["status"])
                    for c in choice["candidates"]], checkpoint_cell_count=len(evidence["records"]), supplemental_trials=1),
                task_audit=audit(manifest,evidence,history), transfer_execution=dict(status="blocked_pending_new_lineage",
                assigned_targets=[], executed_cases=0), scope="Synthetic development design frozen before any new "
                "transfer trial. Discrete wall samples and one-way structural estimates.")
    lock["development_evidence"]["primary_source_sha256"] = evidence["sources"]
    lock["protocol_sha256"] = digest(lock)
    return lock


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
