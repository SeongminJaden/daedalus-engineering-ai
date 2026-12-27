"""Prepare a synthetic helical spring control for a possible APP geometry test."""
import argparse
import io
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from projects.manipulator import embodiment_grating_robust_rate as design
from scripts.audit_app_grating_tube import digest

SOURCE = ("embodiment-grating-robust-rate-v1.json", "02f71197148fdd592c68d18e3ff35dabe84f78dc9874c485288d7f1771cb8be6")
SEGMENTS, SIDES, PHASE = 64, 16, .25
RADIAL_CENTER_TOL_M = 5e-6


def dimensions():
    record = design.rate.io.read(design.rate.io.choice.ROOT, SOURCE)
    selected = record["selected"]
    base = design.rate.spring.SPRING
    if selected["turns"] != 23 or not selected["passing"]:
        raise ValueError("Changed spring selection")
    if not math.isclose(design.rate.spring.properties(dict(base, active_turns=selected["turns"]))["rate_n_m"],
                        selected["properties"]["rate_n_m"], rel_tol=1e-12):
        raise ValueError("Changed spring rate model")
    return selected["turns"], base["mean_coil_diameter_m"], base["wire_diameter_m"]


def mesh_for(turns, diameter, wire, pitch_factor=1.1, wire_scale=1., radial_scale=1.):
    if (type(turns) is not int or not 2 <= turns <= 30 or not all(map(math.isfinite, (diameter, wire)))
            or not 0 < wire < diameter
            or not math.isfinite(pitch_factor) or not 1.01 <= pitch_factor <= 2
            or not math.isfinite(wire_scale) or not .9 <= wire_scale <= 1.08 or wire_scale >= pitch_factor
            or not math.isfinite(radial_scale) or not .9 <= radial_scale <= 1.08):
        raise ValueError("Invalid helix dimensions")
    pitch, radius = pitch_factor*wire, diameter/2
    steps = turns*SEGMENTS
    vertices, faces = [], []
    for i in range(steps+1):
        t = PHASE+2*math.pi*i/SEGMENTS
        radial = np.array([math.cos(t), math.sin(t), 0.])
        tangent = np.array([-radius*math.sin(t), radius*math.cos(t), pitch/(2*math.pi)])
        tangent /= np.linalg.norm(tangent)
        transverse = np.cross(tangent, radial)
        center = radius*radial+np.array([0., 0., pitch*i/SEGMENTS])
        for j in range(SIDES):
            u = 2*math.pi*j/SIDES
            vertices.append(center+wire*wire_scale/2*(radial_scale*math.cos(u)*radial+math.sin(u)*transverse))
    for i in range(steps):
        for j in range(SIDES):
            a, b = i*SIDES+j, i*SIDES+(j+1)%SIDES
            faces.extend(((a, b, b+SIDES), (a, b+SIDES, a+SIDES)))
    # Triangle fans close the two synthetic cut ends.
    for i, reverse in ((0, True), (steps, False)):
        ring = np.asarray(vertices[i*SIDES:(i+1)*SIDES])
        center = len(vertices)
        vertices.append(ring.mean(axis=0))
        for j in range(SIDES):
            a, b = i*SIDES+j, i*SIDES+(j+1)%SIDES
            faces.append((center, b, a) if reverse else (center, a, b))
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
        raise ValueError("Invalid helix surface")
    return mesh


def build():
    scene = trimesh.Scene()
    scene.add_geometry(mesh_for(*dimensions()), node_name="grating-spring", geom_name="grating-spring")
    return scene.export(file_type="glb", include_normals=False)


def plane_loops(mesh):
    """Count closed wire sections on the fixed y=0 plane."""
    segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], [0, 0, 0])
    graph, points = {}, {}
    for line in segments:
        keys = [tuple(np.rint(p/1e-8).astype(int)) for p in line]
        if keys[0] == keys[1]:
            continue
        for k, p in zip(keys, line):
            graph.setdefault(k, set())
            points[k] = p
        graph[keys[0]].add(keys[1])
        graph[keys[1]].add(keys[0])
    if any(len(v) != 2 for v in graph.values()):
        raise ValueError("Open or ambiguous section")
    unseen, loops = set(graph), []
    while unseen:
        pending, group = [unseen.pop()], []
        while pending:
            key = pending.pop()
            group.append(points[key])
            for neighbor in graph[key]:
                if neighbor in unseen:
                    unseen.remove(neighbor)
                    pending.append(neighbor)
        p = np.asarray(group)
        loops.append(dict(x_m=float((p[:, 0].min()+p[:, 0].max())/2),
                          z_m=float((p[:, 2].min()+p[:, 2].max())/2),
                          diameter_x_m=float(np.ptp(p[:, 0])),
                          diameter_z_m=float(np.ptp(p[:, 2]))))
    return sorted(loops, key=lambda r: r["z_m"])


def measure(blob):
    if len(blob) > 256*1024*1024:
        raise ValueError("GLB exceeds local size limit")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=True)
    if list(scene.graph.nodes_geometry) != ["grating-spring"]:
        raise ValueError("Expected one named spring")
    transform, geom = scene.graph["grating-spring"]
    mesh = scene.geometry[geom].copy()
    mesh.apply_transform(transform)
    turns, diameter, wire = dimensions()
    loops = plane_loops(mesh)
    positive = [r for r in loops if r["x_m"] > 0]
    negative = [r for r in loops if r["x_m"] < 0]
    pitch = 1.1*wire
    spacings = np.concatenate([np.diff([r["z_m"] for r in group]) for group in (positive, negative)])
    wire_errors = [abs(r["diameter_z_m"]-wire) for r in loops]
    radial_width_errors = [abs(r["diameter_x_m"]-wire) for r in loops]
    radial_errors = [abs(abs(r["x_m"])-diameter/2) for r in loops]
    length = turns*math.hypot(math.pi*diameter, pitch)
    volume = math.pi*(wire/2)**2*length
    volume_error = abs(float(mesh.volume)-volume)/volume
    counts_ok = len(positive) == turns and len(negative) == turns
    passed = bool(mesh.is_watertight and mesh.is_winding_consistent and counts_ok and len(spacings)
                  and np.max(abs(spacings-pitch)) <= 1e-6 and max(wire_errors, default=math.inf) <= 1e-6
                  and max(radial_width_errors, default=math.inf) <= 1e-6
                  and max(radial_errors, default=math.inf) <= RADIAL_CENTER_TOL_M
                  and volume_error <= .04)
    return dict(sha256=digest(blob), triangles=len(mesh.faces), watertight=bool(mesh.is_watertight),
                winding_consistent=bool(mesh.is_winding_consistent), positive_sections=len(positive),
                negative_sections=len(negative), max_pitch_error_m=float(max(abs(spacings-pitch))) if len(spacings) else None,
                min_pitch_m=float(min(spacings)) if len(spacings) else None,
                max_pitch_m=float(max(spacings)) if len(spacings) else None,
                min_wire_diameter_m=min((r["diameter_z_m"] for r in loops), default=None),
                max_wire_diameter_m=max((r["diameter_z_m"] for r in loops), default=None),
                max_wire_diameter_error_m=max(wire_errors, default=None),
                min_radial_width_m=min((r["diameter_x_m"] for r in loops), default=None),
                max_radial_width_m=max((r["diameter_x_m"] for r in loops), default=None),
                max_radial_width_error_m=max(radial_width_errors, default=None),
                max_radial_center_error_m=max(radial_errors, default=None), volume_m3=float(mesh.volume),
                analytic_volume_m3=volume, relative_volume_error=volume_error, local_pass=passed)


def audit():
    blob = build()
    result = measure(blob)
    if not result["local_pass"]:
        raise ValueError("Authored spring failed local screen")
    return dict(schema="daedalus.app_grating_spring_preflight.v1", design_source_sha256=SOURCE[1],
                dimensions_turns_diameter_wire_m=dimensions(), pitch_factor=1.1, input=result,
                host_approved=False, submission_authorized=False, service_result=False,
                scope="Synthetic cut-wire helix without hooks, with illustrative pitch. Installed extension, "
                      "strength and GPU performance are not modeled. No APP result is established.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--measure", type=Path)
    args = parser.parse_args()
    if args.output and args.measure:
        parser.error("Choose one mode")
    if args.measure:
        if args.measure.stat().st_size > 256*1024*1024:
            parser.error("GLB exceeds local size limit")
        result = measure(args.measure.read_bytes())
    else:
        result = audit()
        if args.output:
            with args.output.open("xb") as f:
                f.write(build())
            if digest(args.output.read_bytes()) != result["input"]["sha256"]:
                raise ValueError("Export identity mismatch")
    print(json.dumps(result, indent=2, allow_nan=False))
