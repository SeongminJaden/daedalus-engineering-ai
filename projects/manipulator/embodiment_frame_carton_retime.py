"""One predeclared one-second carton replay against the failed three-quarter-second control."""
import json
# Load the shared plant before the nested family of study modules.
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_carton_replay as prior

SOURCE = ("embodiment-frame-carton-replay-v1.json","3c9252153a85edff67fab19e51247b8eaf1fb380badea1a58681c9c277ba9325")
ROSTER = (24,32)
io = prior.io


def score(run, base, ticks):
    rows = run["trace"]
    if (ticks not in ROSTER or run["ticks"]!=ticks or io.digest(rows)!=run["trace_sha256"]
            or any(rows[0][k]!=v for k,v in base["start"].items())
            or set(run["checks"])!=set(base["run"]["checks"])
            or rows[0]["command"]!=base["run"]["trace"][0]["command"]):
        raise ValueError("Unmatched initial state, controller or trace")
    checks = {k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    caps = base["caps"]
    checks.update(mass=base["design"]["mass_kg"]<=caps["mass_kg"],
                  torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=caps["stress_pa"])
    if set(checks)!=set(base["checks"]) or (checks["completed"] and rows[-1]["tick"]!=ticks):
        raise ValueError("Different gate set or deadline")
    return dict(checks=checks,passed=all(v is True for v in checks.values()),
                error_at_24_ticks_m=next((r["error_m"] for r in rows if r["tick"]==24),None),
                final_error_m=rows[-1]["error_m"] if checks["completed"] else None,
                final_reference=rows[-1]["reference_q_rad"],trace_sha256=run["trace_sha256"],
                peak_requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],min_gap_mm=run["min_gap_mm"],
                displacement_m=run["displacement_m"],clipped_commands=run["clipped_commands"])


def report():
    base=io.pinned(SOURCE)
    src=prior.seq.prior.replay.source
    refs=(prior.ADAPTED,src.NOMINAL,src.parent.PREP)
    if any(base["sources"].get(name)!=sha for name,sha in refs):
        raise ValueError("Changed source")
    adapted,donor,prep=map(io.pinned,refs)
    action=adapted["rows"]["short"]["adapted"]["radial"]
    target=action["endpoint"]["ik"]["retarget_q_rad"]
    if (base["design"]!=donor["identity"] or base["limits"]!=prep["limits"]
            or base["model"]!=adapted["model"]["sha256"] or base["payload_kg"]!=prior.seq.selection.timing.loaded.MASS
            or base["rates_hz"]!=[32,256] or base["command_m"]!=action["command_m"]
            or base["nominal_static_checks"]["mass"] or base["qualified_end"] is not None):
        raise ValueError("Different action, eligibility or plant")
    baseline=score(base["run"],base,24)
    if baseline["checks"]!=base["checks"] or baseline["passed"] or baseline["final_reference"]!=target:
        raise ValueError("Control differs from pinned failed replay")
    registration=dict(source=SOURCE,roster=ROSTER,new_rollouts=1,goal_m=base["goal_m"],command_m=base["command_m"],
                      start_sha256=io.digest(base["start"]),target_q_rad=target,model=base["model"],design=base["design"],
                      payload_kg=base["payload_kg"],caps=base["caps"],limits=base["limits"],rates_hz=base["rates_hz"])
    seal=io.digest(registration)
    src=prior.seq.prior.static.dowel
    geo,bc=src.sim.source.transfer.wall,src.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if geo.properties(arm)!=donor["properties"]:
        raise ValueError("Different geometry")
    stock=src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run=prior.seq.selection.timing.movement(arm,stock,base["start"],target,base["goal_m"],32,
                                             donor["identity"]["inertia_kg_m2"],prep)
    candidate=score(run,base,32)
    if candidate["checks"]["completed"] and candidate["final_reference"]!=target:
        raise ValueError("Changed final reference")
    return dict(schema="daedalus.frame_carton_retime.v1",registration=registration,registration_sha256=seal,
                controls=base["decisions"],baseline=baseline,candidate=candidate,run=run,
                scope="Exploratory retiming on the reused failed carton task. The 32-tick deadline adds 0.25 s. "
                      "Original rollout reused; one new short-arm simulation, no nominal rollout, no hardware.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
