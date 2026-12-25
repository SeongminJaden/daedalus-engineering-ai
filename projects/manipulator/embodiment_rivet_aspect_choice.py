"""Equal-area hollow-section comparison at six registered latch and clip postures."""
import json
import numpy as np
from . import embodiment_rivet_gauge_choice as gauge
from .embodiment_detour_loaded_gravity import static_at

source = gauge.source
geometry = source.transfer.wall
ARCHIVE = gauge.ARCHIVE.with_name("embodiment-rivet-aspect-choice-v1.json")
SECTIONS = ((40, 80, 4), (50, 70, 4), (60, 60, 4))


def constraints(dimensions):
    width, height, wall = dimensions
    area = width*height - (width-2*wall)*(height-2*wall)
    return (0 < width <= 60 and 0 < height <= 80 and wall == 4 and
            width > 2*wall and height > 2*wall and area == 896)


def poses(task):
    episode = task["cases"]["4.0"]
    legs = [episode["first"], episode["second"]["fixed_gain"]]
    if any(leg["status"] != "passed" or source.digest(leg["run"]["trace"]) != leg["run"]["trace_sha256"]
           for leg in legs):
        raise ValueError("Incomplete development traces")
    a, b = [leg["run"]["trace"] for leg in legs]
    if a[-1]["q_rad"] != b[0]["q_rad"]:
        raise ValueError("Development handoff changed")
    return [(leg, row["tick"], row["q_rad"]) for leg, row in ((1, a[0]), (1, a[-1]), (2, b[-1]))]


def select(cases):
    eligible = [k for k,v in cases.items() if v["eligible"]]
    return min(eligible, key=lambda k:(cases[k]["peak_stress_pa"], k), default=None)


def audit():
    ring = gauge.ring
    dev = gauge.pin(ring.ARCHIVE, gauge.DEV_SHA)
    bracket = gauge.pin(ring.br.ARCHIVE, dev["parent_sha256"])
    clip = gauge.pin(ring.prior.ARCHIVE, bracket["parent_sha256"])
    latch = gauge.pin(ring.parent.ARCHIVE, clip["parent_sha256"])
    if (latch["limits"] != clip["limits"] or latch["payload_kg"] != clip["payload_kg"] or
            latch["payload_kg"] != .125 or latch["policy_sha256"] != clip["policy_sha256"]):
        raise ValueError("Development source mismatch")
    limits = latch["limits"]
    tasks = {"latch":latch,"clip":clip}
    states = {k:poses(t) for k,t in tasks.items()}
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    cases = {}
    for dims in SECTIONS:
        if not constraints(dims):
            raise ValueError("Invalid gauge, area or envelope")
        arm = geometry.section_arm(donor, dims)
        props = geometry.properties(arm)
        beam = props["beam"]
        if dims == SECTIONS[0] and any(t["cases"]["4.0"]["design_sha256"] != props["design_sha256"] for t in tasks.values()):
            raise ValueError("Mismatched reference arm")
        elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
        measure = gauge.loaded.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        rows = []
        for task, records in states.items():
            for leg, tick, q in records:
                load = static_at(arm, beam, elbow, np.array(q), .125)
                pairs = measure(dict(tick=tick,q_rad=q))["pairs"]
                ok = dict(stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs),
                          travel=arm.within_limits(q,tol=0.), stress=load["stress_pa"]<=gauge.STRESS_CAP,
                          holding=load["torque_nm"]<=limits["torque_cap_nm"],
                          displacement=load["displacement_m"]<=limits["displacement_limit_m"])
                rows.append(dict(task=task,leg=leg,tick=tick,q_rad=q,q_sha256=source.digest(q),
                                 load=load,pairs=pairs,checks=ok))
        cases["x".join(map(str,dims))] = dict(dimensions_mm=dims,design_sha256=props["design_sha256"],
            beam=beam,rows=rows,peak_stress_pa=max(r["load"]["stress_pa"] for r in rows),
            eligible=beam["mass_kg"]<=gauge.MASS_CAP and all(all(r["checks"].values()) for r in rows))
    chosen = select(cases)
    seal = source.digest([chosen,cases])
    validation = None
    if chosen == "40x80x4":
        archive = gauge.pin(gauge.loaded.ARCHIVE, gauge.LOADED_SHA)
        case = archive["cases"]["4.0"]
        if case["design_sha256"]!=cases[chosen]["design_sha256"] or archive["policy_sha256"]!=latch["policy_sha256"]:
            raise ValueError("Commissioned design or policy mismatch")
        validation = dict(source_sha256=gauge.LOADED_SHA,payload_kg=archive["payload_kg"],
                          release_sha256=case["release_sha256"],evidence=case["route_evidence"])
    return dict(schema="daedalus.rivet_aspect_choice.v1",section_grid_mm=SECTIONS,envelope_mm=[60,80],
                area_mm2=896,mass_cap_kg=gauge.MASS_CAP,static_stress_cap_pa=gauge.STRESS_CAP,limits=limits,
                development_sources={"latch":clip["parent_sha256"],"clip":bracket["parent_sha256"]},
                development_task_sha256={k:t["task_sha256"] for k,t in tasks.items()},
                payload_kg=.125,policy_sha256=latch["policy_sha256"],cases=cases,choice=chosen,
                choice_sha256=seal,commissioned_rivet=validation)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",",":"), allow_nan=False))
