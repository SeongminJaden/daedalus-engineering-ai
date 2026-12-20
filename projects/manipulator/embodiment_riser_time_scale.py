"""Exploratory 3 s transfer and unchanged 2 s hold on the governing archived riser."""
import json
import numpy as np

from . import embodiment_riser_support_redesign as redesign
from .embodiment_fixture_section_ramp_wall import measure
from .embodiment_intermediate_wall import screen

runner=redesign.runner
FACTOR=1.5


def retime(command, factor):
    if not np.isfinite(factor) or factor<1:
        raise ValueError("Expected a finite slowdown factor of at least one")
    times=np.asarray(command["times_s"])
    duration=times[-1]*factor
    if duration*48!=round(duration*48):
        raise ValueError("Transfer must end on a scoring tick")
    return dict(times_s=np.linspace(0.,duration,len(times)).tolist(),rates_rad_s=(np.asarray(command["rates_rad_s"])/factor).tolist(),
                command_ik=command["command_ik"],status=command["status"])


def study(*, observe=None):
    riser=redesign.evidence.ref.frozen(redesign.RISER,redesign.RISER_SHA)
    manifest,p=runner.cmds.qualification.assets()
    key=lambda c:c["trial"]["support"]["lower_nm_rad"]
    old=max(riser["cases"],key=key)
    cell=old["condition"]
    if (old["task_id"],cell["physical_wall_mm"],cell["velocity_phase"],cell["assignment"])!=("inspection_riser-01",5.94,.5,"torque_only"):
        raise ValueError("Governing archived cell differs")
    task,=(t for t in manifest["tasks"] if t["task_sha256"]==old["task_sha256"])
    commands=runner.fixture.load(runner.COMMANDS,runner.COMMANDS_SHA)
    station,=(s for s in commands["stations"] if s["task_sha256"]==task["task_sha256"])
    _,design,arm=next(t for t in runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    command=retime(station["command"],FACTOR)
    inp=runner.adapter(arm,task,design,command)
    duration=command["times_s"][-1]
    inp["transfer_s"]=duration
    f=p["controller"]["cumulative_adoption_fractions"]
    limits=p["limits"]
    outcome=measure(cell["physical_wall_mm"],controller_wall_mm=cell["predictor_and_estimator_wall_mm"],
                    velocity_phase=cell["velocity_phase"],torque_matches_physical=True,adoption_fractions=f,adoption_updates=len(f),
                    **({"observe":observe} if observe is not None else {}),
                    support=limits["nominal_nm_rad"]*(1-limits["loss_fraction"]),task_id=task["task_id"],command_input=inp)
    r=outcome["outcome"]
    run=r["run"]
    structure=r["structure"]
    support=screen(structure["minimum_nm_rad"],structure["maximum_nm_rad"]) if structure and structure["finite_solution"] else None
    control=runner.fixture.load(runner.evidence.CONTROL,p["source_sha256"][runner.evidence.CONTROL])
    peak=outcome["peaks"].get("displacement_m")
    checks=dict(completed=run["status"]=="completed" and r["sample_count"]==(duration+2)*192,
                timing=run["transfer_end"] is not None and run["transfer_end"]["time_s"]==duration and
                       run["hold_end"] is not None and run["hold_end"]["time_s"]==duration+2,
                dwell=run["criterion"]["ever_qualified"],tracking=run["transfer_position_rms_m"]<=limits["tracking_cap_m"],
                actuator=not any(run["clip_counts"]) and all(a<=b for a,b in zip(run["peak_requested_nm"],p["output_torque_limits_nm"],strict=True)),
                mass=control["worst_manufactured_mass_kg"]<=limits["mass_cap_kg"],
                fit=bool(run["fit"] and run["fit"]["mass_kg"] is not None),
                sampled_displacement=bool(peak and peak["displacement_m"]<=limits["displacement_limit_m"]),
                effective_support=bool(support and support["status_at_common_rating"]=="verified"))
    return dict(schema="daedalus.riser_time_scale.v1",use="exploratory_reuse",v12_sha256=redesign.RISER_SHA,
                command_source_sha256=runner.COMMANDS_SHA,task_id=task["task_id"],task_sha256=task["task_sha256"],
                condition=cell,limits=limits,original_trial=old["trial"],original_failure_reasons=old["failure_reasons"],
                time_scale=FACTOR,transfer_s=duration,hold_s=2.,score_hz=48,plant_hz=192,controller_hz=96,
                joint_knots_sha256=runner.fixture.digest(command["command_ik"]),source_command_sha256=runner.fixture.digest(station["command"]),
                sample_count=r["sample_count"],support=support,peak=peak,run=run,checks=checks,
                failure_reasons=[name for name,passed in checks.items() if not passed],
                scope="Same geometric command with extended transfer deadline. Hold and estimator clock unchanged. "
                      "Load-dependent one-way displacement on sampled rigid dynamics. Scored task reused for exploration.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
