"""A 48-tick comparison to the archived 32-tick label-roll replay."""
import json
import numpy as np
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_label_roll_replay as replay

SOURCE=("embodiment-frame-label-roll-replay-v1.json","b7d6a68656b65abd19f7d8c547dcdde7a377dcdb0068aeec75af0085d9aa23f7")
ROSTER=(32,48)
io,seq=replay.io,replay.seq


def assess(run,source,state,ticks):
    p=source["plan"]
    rows=run["trace"]
    if (ticks not in ROSTER or run["ticks"]!=ticks or io.digest(rows)!=run["trace_sha256"] or
            any(rows[0][k]!=v for k,v in state.items()) or rows[0]["command"]!=source["run"]["trace"][0]["command"] or
            set(run["checks"])!=set(source["run"]["checks"])):
        raise ValueError("Changed trace, initial control, state or clock")
    if run["checks"]["completed"] and (rows[-1]["tick"]!=ticks or not np.allclose(
            rows[-1]["reference_q_rad"],p["fixed_action_and_joint_target"][1],atol=1e-14,rtol=0)):
        raise ValueError("Changed endpoint or incomplete motion")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=p["design"]["mass_kg"]<=p["caps"]["mass_kg"],
                  torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks)!=replay.panel.GATES:
        raise ValueError("Changed physical gates")
    return dict(checks=checks,passed=all(checks.values()),ticks=ticks,trace=run["trace_sha256"],
                original_deadline_error_m=next((r["error_m"] for r in rows if r["tick"]==32),None),
                terminal_error_m=rows[-1]["error_m"] if checks["completed"] else None,
                **{k:run[k] for k in ("peak_requested_nm","stress_pa","min_gap_mm","displacement_m","clipped_commands")})


def report():
    src=seq.prior.replay.source
    refs=(SOURCE,replay.SOURCE,seq.prior.static.FIXTURE,src.NOMINAL,src.parent.PREP)
    control,static,fixture,donor,prep=map(io.pinned,refs)
    p=control["plan"]
    selected=replay.target_for_shared_action(static)
    state=seq.prior.replay.check_release(fixture,donor)
    if (io.digest(p)!=control["plan_sha256"] or any(p["sources"].get(n)!=h for n,h in refs[1:]) or
            io.digest(state)!=p["start_sha256"] or selected is None or list(selected)!=p["fixed_action_and_joint_target"]
            or p["model"]!=static["model"]["sha256"] or p["design"]!=donor["identity"] or
            p["caps"]!=donor["caps"] or p["limits"]!=prep["limits"] or p["rates_hz"]!=[32,256]
            or p["payload_kg"]!=seq.selection.timing.loaded.MASS):
        raise ValueError("Different static action, achieved release or physical model")
    baseline=assess(control["run"],control,state,32)
    if baseline["checks"]!=control["checks"] or baseline["passed"]:
        raise ValueError("Different failed baseline")
    reg=dict(sources=dict(refs),original_plan_sha256=control["plan_sha256"],roster_ticks=ROSTER,
             rates_hz=p["rates_hz"],model=p["model"],start_sha256=p["start_sha256"],goal_m=p["goal_m"],
             action_and_joint_target=p["fixed_action_and_joint_target"],caps=p["caps"],limits=p["limits"],
             design=p["design"],payload_kg=p["payload_kg"],new_rollouts=1)
    seal=io.digest(reg)
    dowel=seq.prior.static.dowel
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if geo.properties(arm)!=donor["properties"]:
        raise ValueError("Different plant")
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=seq.selection.timing.movement(arm,stock,state,selected[1],p["goal_m"],48,p["design"]["inertia_kg_m2"],prep)
    candidate=assess(run,control,state,48)
    return dict(schema="daedalus.frame_label_roll_retime.v1",registration=reg,registration_sha256=seal,
                baseline=baseline,candidate=candidate,run=run,original_abstentions=control["baseline"],
                shortest_passing_observed_ticks=next((r["ticks"] for r in (baseline,candidate) if r["passed"]),None),
                scope="One exploratory longer movement on a reused synthetic fixture. Both cube methods share one "
                      "issued command. Achieved commissioning release, unchanged gains, limits and endpoint. No hardware.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
