"""Replay the reference-adverse rate on the selected 23-turn spring."""
import numpy as np
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_grating_spring_mismatch as previous

ROBUST = ("embodiment-grating-robust-rate-v1.json",
          "02f71197148fdd592c68d18e3ff35dabe84f78dc9874c485288d7f1771cb8be6")
io = previous.io


def initial_request(control, shoulder, old_turns, new_turns):
    # Recover rigid demand from the archived motor command, then subtract the
    # new assist. At this common posture, spring rate scales as 1 / turns.
    result = list(control["command"]["requested_nm"])
    result[shoulder] += control["assist_nm"] * (1 - old_turns / new_turns)
    return result


def audit():
    robust, original, fore, rate = map(io.pinned, (ROBUST, previous.CONTROL, previous.mount.choice.MOTION, previous.mount.RATE))
    chosen = robust["selected"]
    spec = dict(original["spring"], active_turns=chosen["turns"])
    props = previous.motion.spring.properties(spec)
    if (props != chosen["properties"] or robust["sources"].get(previous.mount.RATE[0]) != previous.mount.RATE[1]
            or not chosen["passing"] or original["candidate"] != fore["candidate"]):
        raise ValueError("Design selection or plant mismatch")
    screen, factor = previous.adverse_factor(rate["inputs"], props["rate_n_m"])
    if max(row["reference_peak_nm"] for row in screen) != chosen["minimum_required_cap_nm"]:
        raise ValueError("Reference torque mismatch")
    _, p, starts, _, _ = previous.motion.source.prepare()
    *_, prep = previous.motion.source.relay.socket.previous.registry()
    if (p["caps"] != original["caps"] or p["limits"] != original["limits"] or
            p["selected_goal_m"] != original["goal_m"] or p["payload_kg"] != fore["payload_kg"] or
            (p["rates_hz"],p["ticks"]) != ([32,256],64)):
        raise ValueError("Task protocol mismatch")
    cases = []
    for start, path, baseline in zip(starts, fore["cases"], original["cases"], strict=True):
        donor, _, state, ident = start
        wall = cap.sim.source.transfer.wall
        arm = wall.section_arm(donor, previous.motion.deep.SECTION_MM)
        old = baseline["run"]
        if (wall.properties(arm)["design_sha256"] != fore["candidate"]["arm_sha256"]
                or baseline["donor"] != path["donor"] or path["donor"] != dict(identity=ident,release_sha256=io.digest(state))
                or io.digest(old["trace"]) != old["trace_sha256"]
                or any(old["trace"][0][k] != v for k,v in state.items())):
            raise ValueError("Donor or control trace mismatch")
        shoulder, = (i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder")
        expected = initial_request(old["trace"][0], shoulder, original["spring"]["active_turns"], chosen["turns"])
        run = previous.replay(arm,state,np.asarray(path["reference_end"]),p["selected_goal_m"],spec,fore["candidate"],p,prep,factor)
        trace = run["trace"]
        if (not np.allclose(trace[0]["command"]["requested_nm"], expected, atol=1e-12, rtol=0)
                or any(trace[0][k] != v for k,v in state.items()) or
                any(row["reference_q_rad"] != path["samples"][row["tick"]]["q_rad"] for row in trace)):
            raise ValueError("Initial nominal-23 controller, release or reference mismatch")
        cases.append(dict(donor=path["donor"], control_24_turn_trace_sha256=old["trace_sha256"],
                          expected_initial_requested_nm=expected, run=run))
    return dict(schema="daedalus.grating_robust_feedback.v1", sources=dict((ROBUST,previous.CONTROL,previous.mount.choice.MOTION,previous.mount.RATE)),
                spring=spec, candidate=fore["candidate"], nominal_rate_n_m=props["rate_n_m"],plant_rate_n_m=factor*props["rate_n_m"],
                plant_factor=factor, reference_screen=screen, goal_m=p["selected_goal_m"], caps=p["caps"],limits=p["limits"],
                cases=cases, scope="Only the reference-adverse weak plant was simulated. Nominal and stronger 23-turn plants untested. "
                "Two prescribed donor releases; ideal massless spring and installation, sampled structural and stock checks.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
