"""Revalidate the 4 mm contact candidate from folded rest under the bayonet torque cap."""
import json
from . import embodiment_lateral_rotor_commission as commission
from . import embodiment_bayonet_wall_contact as contact
from . import embodiment_bayonet_commissioning_parity as parity

source = contact.source
SHA = "189f89bba8bb7df2f26cd32542615154773db7e76382ade10d2170391923733e"
ARCHIVE = contact.ARCHIVE.with_name("embodiment-bayonet-wall-commission-v1.json")


def audit():
    pin = source.radial.previous.pinned
    matched = pin(contact.ARCHIVE,SHA)
    stock = pin(contact.demand.registry.ARCHIVE,contact.demand.REGISTRY_SHA)
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol = pin(ARCHIVE.with_name(name),commission.PINS[name])
    thin = pin(parity.ARCHIVE,contact.timegrid.parent.touch.parent.PREFIX_SHA)
    bayonet = pin(parity.task.parent.ARCHIVE,parity.task.SHA)
    if bayonet["task"]["task_sha256"] != matched["task_sha256"] or thin["task_sha256"] != matched["task_sha256"]:
        raise ValueError("Different bayonet goals or prefix")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,4.))
    props = source.transfer.wall.properties(arm)
    model = matched["candidate_model"]
    c = protocol["cases"]["short"]
    start = dict(q_rad=c["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=c["start_q_rad"])
    reference = stock["candidate"]["movement"]
    cap = matched["limits"]["torque_cap_nm"]
    if (props!=stock["properties"]["4.0"] or model["arm_sha256"]!=props["design_sha256"]
            or stock["part"]!=model["drive"] or model["inertia_kg_m2"]!=stock["rotor_inertia_kg_m2"]
            or protocol["limits"]!=stock["limits"] or protocol["payload_kg"]!=stock["payload_kg"]
            or source.digest(start)!=thin["rest_sha256"] or cap!=thin["candidate_cap_nm"]
            or (protocol["control_hz"],protocol["plant_hz"],protocol["kp"],protocol["kd"],protocol["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Different drive, assembly, load, rest or control protocol")
    prediction = parity.check_phase(reference,start,64,stock["limits"]["torque_cap_nm"],cap)
    measure = commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    setup = dict(protocol,limits=dict(protocol["limits"],torque_cap_nm=cap))
    if setup["limits"]!=matched["limits"]:
        raise ValueError("Different bayonet limits")
    movement = commission.phase(arm,measure,start,c["target_q_rad"],c["target_tcp_m"],64,model["inertia_kg_m2"],setup)
    if movement["source_reference_sha256"]!=reference["source_reference_sha256"] or source.digest(movement["trace"])!=movement["trace_sha256"]:
        raise ValueError("Changed joint references or trace")
    change = prediction["first_change"]
    if change is None:
        raise ValueError("Expected archived commissioning control to bind")
    tick = change["tick"]
    original, revised = reference["trace"][tick],movement["trace"][tick]
    if (movement["trace"][:tick]!=reference["trace"][:tick] or parity.state(original)!=parity.state(revised)
            or original["command"]["requested_nm"]!=revised["command"]["requested_nm"]
            or revised["command"]["applied_nm"][change["axis"]]!=change["candidate_applied_nm"]
            or movement["checks"]["unclipped"]):
        raise ValueError("First binding command disagrees with identical prefix")
    blocked=dict(status="blocked_commissioning",result=None)
    return dict(schema="daedalus.bayonet_wall_commission.v1",sources=[SHA,contact.demand.REGISTRY_SHA,commission.PINS[name],
                contact.timegrid.parent.touch.parent.PREFIX_SHA,parity.task.SHA],task_sha256=matched["task_sha256"],
                goals_m=bayonet["task"]["goals_m"],identity=model,folded_rest_sha256=source.digest(start),
                original_cap_nm=stock["limits"]["torque_cap_nm"],new_limits=setup["limits"],baseline_trace_sha256=reference["trace_sha256"],
                first_change=change,movement=movement,movement_gates=list(commission.MOTION_GATES),
                failed_movement_gates=[k for k in commission.MOTION_GATES if not movement["checks"][k]],
                hold=blocked,marks=[dict(blocked,goal_m=g) for g in bayonet["task"]["goals_m"]],
                placement_release=None,posture_transition=blocked,contact=blocked,
                prior_matched_state_result=matched["decisions"]["4.0"],full_prefix_pass=False)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
