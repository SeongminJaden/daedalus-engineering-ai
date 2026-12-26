"""Three closed-loop wall replays with matched nominal achieved release and fixed reference."""
import math
from core.assembly import forward_kinematics
from . import embodiment_guide_rail_section_schedule as guide

io, sim, gate, source = guide.io, guide.sim, guide.gate, guide.source
INTERVAL = ("embodiment-coverage-wall-interval-v1.json","e1e65f87ae7e75782c41c0fe2563488eed0fa82f0799e98c6bdcdf1798e2f867")
OFFSETS = (0.,-.10,.10)


def audit():
    interval, rail, donor, prep = map(io.pinned,(INTERVAL,guide.CONTROL,source.NOMINAL,source.parent.PREP))
    choice = interval["decision"]["body"]
    name = guide.SECTIONS[0]
    old, = [r for r in rail["trials"] if r["ticks"] == 32 and r["goal_m"] == rail["protocol"]["goals_m"][0]]
    baseline = old["ungated_run"]
    state = donor["release"]
    goal = old["goal_m"]
    endpoint = old["ik"]["retarget_q_rad"]
    src = choice["development"][name][0]
    if (choice["selected"] != name or src["trace_sha256"] != baseline["trace_sha256"]
            or old["request_status"] != "issued" or old["ik"]["position_status"] != "reached"
            or donor["limits"] != prep["limits"] or donor["caps"] != rail["protocol"]["caps"]
            or donor["payload_kg"] != gate.dynamics.loaded.MASS or donor["rates_hz"] != [32,256]
            or io.digest(state) != rail["protocol"]["release_sha256"] or io.digest(baseline["trace"]) != baseline["trace_sha256"]
            or donor["identity"] != rail["protocol"]["identity"]):
        raise ValueError("Unmatched frozen control")
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    base = bc._changed_forearm_length(bc.build_arm(),-.02)
    width,height,wall = donor["section_mm"]
    rotor = donor["identity"]["inertia_kg_m2"]
    records = []
    fk = None
    for offset in OFFSETS:
        geometry = [width,height,wall+offset]
        arm = geo.section_arm(base,tuple(geometry))
        props = geo.properties(arm)
        bench, = [v for v in src["cases"] if v["offset_mm"] == offset]
        mass = donor["identity"]["mass_kg"] + (props["beam"]["mass_kg"]-donor["properties"]["beam"]["mass_kg"])
        positions = [forward_kinematics(arm,q).tool_position().tolist() for q in (state["q_rad"],endpoint)]
        if not offset:
            if props != donor["properties"]:
                raise ValueError("Nominal section identity changed")
            fk = positions
        if positions != fk or not math.isclose(mass,bench["mass_kg"],abs_tol=1e-12,rel_tol=0):
            raise ValueError("Mismatched joint geometry or modeled mass")
        stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run = gate.dynamics.movement(arm,stock,state,endpoint,goal,32,rotor,prep)
        if not offset and run != baseline:
            raise ValueError("Nominal replay failed full output parity")
        if any(run["trace"][0][k] != v for k,v in state.items()) or io.digest(run["trace"]) != run["trace_sha256"]:
            raise ValueError("Changed initial state or trace")
        reference = baseline["trace"][:len(run["trace"])]
        if any(r["reference_q_rad"] != b["reference_q_rad"] for r,b in zip(run["trace"],reference,strict=True)):
            raise ValueError("Reference trajectory changed")
        failure = [k for k in source.base.GATES if run["checks"].get(k) is not True]
        for label,value in (("mass_kg",mass),("stress_pa",run["stress_pa"]),("requested_torque_nm",run["peak_requested_nm"])):
            if value > donor["caps"][label]:
                failure.append(label)
        low,high = bench["stress_pa"]
        records.append(dict(offset_mm=offset,section_mm=geometry,properties=props,mass_kg=mass,run=run,
                            fixed_wrench_interval_pa=[low,high],actual_minus_lower_pa=run["stress_pa"]-low,
                            actual_minus_upper_pa=run["stress_pa"]-high,passed=not failure,failures=failure,
                            independently_commissioned=(offset==0)))
    return dict(schema="daedalus.guide_rail_wall_replay.v1",sources=dict([INTERVAL,guide.CONTROL,source.NOMINAL,source.parent.PREP]),
                protocol=dict(goal_m=goal,release=state,release_sha256=io.digest(state),ik=old["ik"],decision=old["decision"],
                              policy_sha256=rail["protocol"]["model_sha256"],payload_kg=donor["payload_kg"],rates_hz=donor["rates_hz"],
                              caps=donor["caps"],limits=prep["limits"],shoulder_inertia_kg_m2=rotor,ticks=32,matched_fk_m=fk),
                rows=records,scope="First reused development mark only. Changed wall enters both inverse-dynamics controller and "
                "plant, stock and beam models. Changed sections start from the nominal commissioned state. No transfer scoring.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
