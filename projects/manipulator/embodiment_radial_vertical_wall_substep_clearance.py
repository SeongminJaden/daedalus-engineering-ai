"""Reconstruct held-torque plant steps and bound the interpolant of their endpoint states."""
from itertools import combinations
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_wall_interval_clearance as parent

PARENT = "ac0254101cfe9ba9d8e9be2b6ea9491b81bbf656a05e6c689db89f6520ce89d2"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-radial-vertical-wall-substep-clearance-v1.json")
physics = parent.prefix.timing.physics
digest = parent.prefix.timing.digest


def reconstruct(arm, traces):
    step = physics.loaded.replay.SCHEDULE.servo.midpoint_step
    q, v = (np.array(traces[0][0][k]) for k in ("q_rad", "qd_rad_s"))
    nodes = [[q.tolist(), v.tolist()]]
    commands = []
    for trace in traces:
        for current, expected in zip(trace, trace[1:]):
            if current["q_rad"] != q.tolist() or current["qd_rad_s"] != v.tolist():
                raise ValueError("Plant state differs at interval start")
            tau = np.array(current["command"]["applied_nm"])
            commands.append(tau.tolist())
            for _ in range(8):
                q,v = step(arm,q,v,tau,1/256,plant_acceleration=physics.loaded.solve)
                nodes.append([q.tolist(), v.tolist()])
            if expected["q_rad"] != q.tolist() or expected["qd_rad_s"] != v.tolist():
                raise ValueError("Plant endpoint differs from archived q or velocity")
    return nodes, commands


def clearance(arm, nodes):
    boxes = {}
    for link in arm.links:
        section = link.genome.section
        half = np.array([link.length_m,section.outer_height_m,section.outer_width_m])/2
        boxes[link.name] = (link.name,np.array([half[0],0.,0.]),half)
    adjacent = {frozenset((j.parent,j.child)) for j in arm.joints}
    pairs = [p for p in combinations(boxes,2) if frozenset(p) not in adjacent]
    if len(pairs) != 10:
        raise ValueError("Unexpected stock pair roster")
    radii = parent.bounds._relative_radii(arm,boxes,pairs)
    positions = np.array([q for q,_ in nodes])
    rows = []
    for q0,q1 in zip(positions,positions[1:]):
        dq = q1-q0
        frames = forward_kinematics(arm,q0+dq/2).link_transforms
        world = {n:(f[:3,3]+f[:3,:3]@boxes[n][1], f[:3,:3], boxes[n][2]) for n,f in frames.items()}
        margins = []
        for pair in pairs:
            a,b = pair
            witness = parent.bounds.box_projection_margin(*world[a],*world[b])
            motion = math.fsum(parent.bounds._tracking_chord(r,abs(dq[i])/2,1.) for i,_,r in radii[pair])
            lower = parent.bounds._tracking_lower(witness["projection_margin_m"]-witness["roundoff_guard_m"],motion)
            margins.append(1000*lower)
        rows.append(margins)
    return pairs,rows


def audit():
    pin = parent.prefix.paths.radial.previous.pinned
    old = pin(parent.ARCHIVE,PARENT)
    final, q_ticks, joins, hashes = parent.route()
    first = pin(parent.prefix.ARCHIVE,parent.PREFIX_SHA)
    hold = pin(parent.HOLD_PATH,parent.HOLD_SHA)
    runs = [s["run"] for s in first["rows"]]+[hold]+[s["run"] for s in final["rows"]]
    paths = parent.prefix.paths
    arm = paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,4))
    if (old["trace_sha256"] != hashes or old["q_states_sha256"] != digest(q_ticks.tolist())
            or old["task"] != final["task"] or old["design_sha256"] != paths.transfer.wall.properties(arm)["design_sha256"]
            or final["payload_kg"] != physics.loaded.MASS or (final["control_hz"],final["plant_hz"]) != (32,256)):
        raise ValueError("Source route, design or loaded plant mismatch")
    nodes, commands = reconstruct(arm,[r["trace"] for r in runs])
    if [q for q,_ in nodes[::8]] != q_ticks.tolist() or len(commands) != 280:
        raise ValueError("Reconstructed clock or route mismatch")
    pairs, rows = clearance(arm,nodes)
    bounds = np.array(rows)
    index,pair = map(int,np.unravel_index(bounds.argmin(),bounds.shape))
    return dict(schema="daedalus.vertical_wall_substep_clearance.v1",sources={**old["sources"],parent.ARCHIVE.name:PARENT},
                task=old["task"],model_sha256=old["model_sha256"],design_sha256=old["design_sha256"],trace_sha256=hashes,
                control_hz=32,plant_hz=256,payload_kg=final["payload_kg"],site_start_ticks=joins,
                verified_endpoint_count=len(commands),verified_initial_state=True,plant_node_count=len(nodes),
                q_qd_nodes_sha256=digest(nodes),applied_nm_sha256=digest(commands),pairs=pairs,
                lower_mm_by_substep_pair=rows,certification_threshold_mm=1e-6,
                certified_count=int((bounds>1e-6).sum()),unresolved_count=int((bounds<=1e-6).sum()),
                weakest=dict(substep=index,controller_tick=index//8,pair=pairs[pair],lower_mm=rows[index][pair],
                             q0_rad=nodes[index][0],q1_rad=nodes[index+1][0],time_s=[index/256,(index+1)/256]),
                scope="Model stock separation along joint-linear chords between numerical midpoint-integrator endpoints")


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
