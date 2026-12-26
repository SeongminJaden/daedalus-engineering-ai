"""Continue two commissioned arms from their achieved first guide-rail mark to the second."""
from . import embodiment_guide_rail_wall_commission as parent

io,source,sim = parent.io,parent.source,parent.sim
RELEASE = ("embodiment-guide-rail-wall-commission-v1.json","75ac1dc76d3004fc198b7e5010d0c4a413193cb27e6d1b98d5f4e9d4daa109d0")


def handoff(run,assessment):
    if run is None:
        return None
    if io.digest(run["trace"]) != run["trace_sha256"] or assessment["trace_sha256"] != run["trace_sha256"]:
        raise ValueError("Invalid predecessor trace")
    if assessment["passed"] is not True or assessment["allowed"] is not True or run["stop"] is not None:
        return None
    if run["ticks"] != 32 or run["trace"][-1]["tick"] != 32:
        raise ValueError("Incomplete successful predecessor")
    return {k:run["trace"][-1][k] for k in source.base.STATE}


def audit():
    commission,rail,donor,prep = map(io.pinned,(RELEASE,parent.replay.guide.CONTROL,source.NOMINAL,source.parent.PREP))
    goals = rail["protocol"]["goals_m"]
    if (len(goals) != 2 or commission["protocol"]["goal_m"] != goals[0]
            or rail["protocol"]["model_sha256"] != commission["protocol"]["policy_sha256"]
            or prep["limits"] != commission["protocol"]["limits"] or donor["caps"] != commission["protocol"]["caps"]):
        raise ValueError("Unmatched guide-rail task or controls")
    old, = [r for r in rail["trials"] if r["goal_m"]==goals[0] and r["ticks"]==32]
    nominal = parent.replay.guide.mark(goals[0],old["request_status"],old["forecast"],old["ungated_run"],donor)
    if (nominal["passed"] != old["ungated_pass"] or
            nominal["trace_sha256"] != commission["controls"]["nominal_own_release"]["trace_sha256"]):
        raise ValueError("Unmatched nominal first mark")
    changed = commission["leg"]
    if changed and changed["assessment"]["goal_m"] != goals[0]:
        raise ValueError("Unmatched changed first mark")
    branches = [(donor["section_mm"],donor["identity"],old["ungated_run"],nominal,donor["release"]),
                (commission["section_mm"],commission["identity"],changed["run"] if changed else None,
                 changed["assessment"] if changed else None,commission["release"])]
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    results = []
    for section,identity,first,assessment,release in branches:
        start = handoff(first,assessment)
        second = None
        if start is not None:
            if any(first["trace"][0][k] != v for k,v in release.items()):
                raise ValueError("First mark did not start at own release")
            arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(section))
            if geo.properties(arm)["design_sha256"] != identity["arm_sha256"]:
                raise ValueError("Changed sequence plant")
            measure = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
            query_protocol = dict(policy_sha256=rail["protocol"]["model_sha256"],goal_m=goals[1])
            second = parent.mark(arm,measure,start,query_protocol,donor,prep,rail,identity)
        passed = bool(second and second["assessment"]["passed"] is True)
        results.append(dict(section_mm=section,identity=identity,commissioned_release_sha256=io.digest(release) if release else None,
                            first=assessment,handoff=start,handoff_sha256=io.digest(start) if start else None,second=second,
                            second_status=second["assessment"]["request_status"] if second else "blocked_prefix",
                            route_passed=passed))
    return dict(schema="daedalus.guide_rail_wall_sequence.v1",sources=dict([RELEASE,parent.replay.guide.CONTROL,source.NOMINAL,
                source.parent.PREP,parent.gate.DRAWER,parent.gate.prior.CABLE,source.base.ADAPTER,parent.replay.guide.dev.replay.ADAPTER]),
                policy_sha256=rail["protocol"]["model_sha256"],goals_m=goals,ticks_per_leg=[32,32],payload_kg=donor["payload_kg"],
                rates_hz=donor["rates_hz"],caps=donor["caps"],limits=prep["limits"],branches=results,
                scope="Ordered reuse of two previously independent development marks. Each branch uses its own first-leg terminal state. "
                      "Forecast gate precedes replay. No additional timing, tuning or physical validation.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
