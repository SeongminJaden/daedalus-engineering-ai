"""Timed joint feedback from verified frozen Cartesian policy commands at one arch origin."""
import json

from . import embodiment_arch_trace_demo as lineage
from . import embodiment_cartesian_arch_payload as dynamics
from . import embodiment_frozen_clone_adapter as adapter

family = dynamics.family
VARIANTS = ("both", "unreachable_control")


def evaluate(arm, variant):
    rows = variant["rows"]
    calls = []
    for row in rows:
        request = adapter.make_request(row["observed_m"],row["goal_m"])
        response = adapter.infer(request)
        if response["command_target_xyz_m"] != row["command_m"]:
            raise ValueError("Archived command disagrees with pinned policy")
        calls.append(dict(knot=row["sample"],request_sha256=request["request_sha256"],
                          response_sha256=family.digest(response),ik_success=row["ik"]["success"],
                          passes_static_knot=row["passes"],retained_q_rad=row["retained_q_rad"]))
    trial = dict(rows=rows)
    timing = dynamics.retime(arm,trial,0.)
    dt = 2*timing["minimum_common_segment_s"] if timing["status"]=="bounded" else None
    run = dynamics.simulate(arm,trial,dt,0.) if dt else None
    return dict(source_rows_sha256=family.digest(rows),targets_sha256=variant["target_sha256"],calls=calls,
                initial_q_rad=rows[0]["retained_q_rad"],initial_qd_rad_s=[0.]*arm.dof,
                timing=timing,segment_s=dt,run=run,
                peak_requested_nm=max((abs(x) for c in run["commands"] for x in c["requested_nm"]),default=None)
                if run else None)


def study():
    load = family.base.retime.policy.segments.load
    src = load(*lineage.SOURCE)
    spec = adapter.contract()
    arm = family.bc._changed_forearm_length(family.bc.build_arm(),.02)
    design = family.digest(arm.model_dump(mode="json"))
    if (src["checkpoint_sha256"]!=spec["checkpoint_sha256"] or src["design_sha256"]!=design
            or src["ik_protocol"]!=family.paths.PROTOCOL):
        raise ValueError("Changed source design, checkpoint or IK protocol")
    group, = (g for g in src["groups"] if g["source_record_id"]==lineage.EXAMPLE_RECORD)
    origin_src = load(*dynamics.SOURCE)
    route, = (r for r in origin_src["references"] if r["record_id"]==group["source_record_id"])
    if (src["source_sha256"]!=dynamics.SOURCE[1] or route["split"]!="held_out"
            or route["task_id"]!=group["source_task_id"] or group["origin_m"]!=[.45,.18,.03]):
        raise ValueError("Changed route identity or split")
    seed = src["ik_protocol"]["seed_rad"]
    return dict(schema="daedalus.arch_command_feedback.v1",sources=dict([lineage.SOURCE,dynamics.SOURCE]),
                policy="clone",contract_sha256=family.digest(spec),adapter_protocol_sha256=spec["protocol_sha256"],
                weights_sha256=spec["weights_sha256"],checkpoint_file_sha256=spec["checkpoint_file_sha256"],
                checkpoint_sha256=spec["checkpoint_sha256"],design_sha256=design,source_task_id=route["task_id"],
                source_record_id=route["record_id"],origin_m=group["origin_m"],split=route["split"],
                ik_seed_rad=seed,ik_seed_sha256=family.digest(seed),protocol=dict(control_hz=40,plant_hz=800,
                kp=36,kd=12,clamp_nm=10,payload_kg=0,tolerance_m=.001,timing_samples_per_segment=21,
                duration_multiplier=2,interpolation="rest-to-rest joint quintics",integrator="explicit midpoint"),
                variants={n:evaluate(arm,group["variants"][n]) for n in VARIANTS},
                scope="One reused synthetic arch origin. Archived commands and IK knots remain fixed while feedback "
                      "tracks the joint reference, beginning at the accepted first knot at rest. No simulated approach, "
                      "online policy replanning, contact, collision, structural allowable or hardware assessment. "
                      "Beam peaks are sampled instantaneous clamped-forearm estimates.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
