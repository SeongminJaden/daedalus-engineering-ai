"""Single 80-tick task replay from the authenticated loaded, tall-section release."""
import json
import numpy as np
from . import embodiment_encoder_deep_commission as prior

CONTROL = ("embodiment-encoder-deep-commission-v1.json",
           "cfa7e47cd9790847dddd5010cbf3dd8bd8d13412332f9f9ec9ee3165c887c004")
TICKS = 80


def summarize(run,checks):
    return dict(status="passed" if all(checks.values()) else "failed",checks=checks,
                duration_s=run["ticks"]/32,peak_requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],
                min_gap_mm=run["min_gap_mm"],displacement_m=run["displacement_m"],clipped_commands=run["clipped_commands"],
                terminal_error_m=run["trace"][-1]["error_m"] if run["checks"]["completed"] else None,
                trace_sha256=run["trace_sha256"])


def inputs(control):
    prior.validate_handoffs(control)
    p=control["plan"]
    if (control["status"]!="failed" or [k for k,v in control["checks"].items() if not v]!=["torque_budget"]
            or not control["admission"]["admitted"] or not np.allclose(control["command_m"],p["goal_m"],atol=1e-14,rtol=0)
            or p["rates_hz"]!=[32,256] or control["ik"]["position_status"]!="reached"
            or control["ik"]["retarget_q_rad"]!=control["target_static"]["q_rad"]
            or not np.allclose(control["run"]["trace"][-1]["reference_q_rad"],control["ik"]["retarget_q_rad"],atol=1e-14,rtol=0)):
        raise ValueError("Different control outcome, command or endpoint")
    return p,control["release"],control["ik"]["retarget_q_rad"]


def report():
    enc=prior.enc
    control=enc.io.pinned(CONTROL)
    p,state,q=inputs(control)
    src,dowel=enc.cam.seq.prior.replay.source,enc.cam.seq.prior.static.dowel
    refs=(prior.CHOICE,src.NOMINAL,src.parent.PREP)
    if any(p["sources"].get(n)!=h for n,h in refs):
        raise ValueError("Changed design or protocol sources")
    choice,donor,prep=map(enc.io.pinned,refs)
    geo,bc=dowel.sim.source.transfer.wall,dowel.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),prior.SECTION)
    props=geo.properties(arm)
    design=p["design"]
    chosen,=[r for r in choice["rows"] if r["design_sha256"]==choice["selected_static"]]
    if (props!=chosen["properties"] or design["arm_sha256"]!=chosen["design_sha256"]
            or chosen["mass_kg"]!=design["mass_kg"] or p["limits"]!=prep["limits"]
            or design["inertia_kg_m2"]!=donor["identity"]["inertia_kg_m2"]):
        raise ValueError("Changed selected plant or limits")
    plan=dict(control=CONTROL,parent_plan_sha256=control["plan_sha256"],release_sha256=enc.io.digest(state),
              release=state,goal_m=p["goal_m"],command_m=control["command_m"],policy_sha256=p["policy_sha256"],
              target_q_rad=q,design=design,payload_kg=prior.MASS,ticks=TICKS,rates_hz=p["rates_hz"],caps=p["caps"],
              limits=p["limits"],commissioning_traces={k:v["run"]["trace_sha256"] for k,v in control["commissioning"].items()})
    seal=enc.io.digest(plan)
    stock=dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=enc.route.drain.loaded.timed.prior.mass_plant.movement(arm,arm,stock,state,q,p["goal_m"],TICKS,
                                                               design["inertia_kg_m2"],prep,mass=prior.MASS)
    enc.comparison.verify_trace(run,state)
    if run["checks"]["completed"] and (run["trace"][-1]["tick"]!=TICKS or
            not np.allclose(run["trace"][-1]["reference_q_rad"],q,atol=1e-14,rtol=0)):
        raise ValueError("Revised clock or endpoint mismatch")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=design["mass_kg"]<=p["caps"]["mass_kg"],torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks)!=set(control["checks"]):
        raise ValueError("Task gate roster changed")
    at64=next((r["error_m"] for r in run["trace"] if r["tick"]==64),None)
    return dict(schema="daedalus.encoder_deep_retime.v1",plan=plan,plan_sha256=seal,control=summarize(control["run"],control["checks"]),
                trial=summarize(run,checks),original_deadline_trial_error_m=at64,run=run,
                scope="Exploratory retiming on the same synthetic target after the original torque miss. "
                      "Actual commissioned 100 g release, one revised movement, unchanged gates; no hardware validation.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
