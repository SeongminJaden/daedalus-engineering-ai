"""Offline paired STEP and GLB controls for a rigid two-dowel insertion."""
import argparse
from hashlib import sha256
import io
import json
from pathlib import Path

import numpy as np
import trimesh
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

PIN_RADIUS = 5.
HOLE_RADIUS = 5.05
PITCH = 60.


def margins(mesh, pin_pitch=60.08):
    """Check ideal round gauges at the midplane of the extruded plate, in mm."""
    centers = np.array([[0, -pin_pitch/2, 0], [0, pin_pitch/2, 0]])
    _, distances, _ = trimesh.proximity.closest_point_naive(mesh, centers)
    return ((distances-PIN_RADIUS)*1000).round(5).tolist()


def build(directory):
    import build123d as cad

    directory.mkdir(parents=True, exist_ok=False)
    plate = cad.Box(32, 90, 14)
    for sign in (-1, 1):
        plate -= cad.Pos(0, sign*PITCH/2, 0)*cad.Cylinder(HOLE_RADIUS, 18)
    plate.label = "dowel-plate"
    pins = []
    for i, y in enumerate((-30.04, 30.04)):
        pin = cad.Pos(0, y, 0)*cad.Cylinder(PIN_RADIUS, 20)
        pin.label = f"dowel-{i}"
        pins.append(pin)
    assembly = cad.Compound(children=[plate, *pins], label="dowel-pair")
    step = directory/"dowel-pair.step"
    if not cad.export_step(assembly, step, timestamp="2026-12-18T00:00:00"):
        raise ValueError("STEP export failed")
    result = dict(schema="daedalus.dowel_pair.v1", build123d=cad.__version__,
                  step_sha256=sha256(step.read_bytes()).hexdigest(),
                  pin_diameter_mm=10, hole_diameter_mm=10.1, hole_pitch_mm=PITCH, pin_pitch_mm=60.08,
                  nominal_radial_margin_um=10, negative_control_pitch_mm=60.12, trials=[])
    for name, tolerance, angle in (("fine", .001, .05), ("coarse", .2, .6)):
        shape = cad.import_step(step)
        expected = 32*90*14 - 2*np.pi*HOLE_RADIUS**2*14 + 2*np.pi*PIN_RADIUS**2*20
        if len(shape.solids()) != 3 or abs(shape.volume-expected) > 1e-5:
            raise ValueError("Assembly volume or solid count mismatch")
        scene = trimesh.Scene()
        for part in shape.children:
            axes = sorted((tuple(f.axis_of_rotation.position)[:2], f.radius,
                           tuple(f.axis_of_rotation.direction)) for f in part.faces()
                          if f.geom_type == cad.GeomType.CYLINDER)
            expected_axes = {"dowel-plate": [(-30., 5.05), (30., 5.05)],
                             "dowel-0": [(-30.04, 5.)], "dowel-1": [(30.04, 5.)]}
            if len(axes) != len(expected_axes[part.label]):
                raise ValueError("Unexpected cylindrical face count")
            for (xy, radius, direction), (y, expected_radius) in zip(axes, expected_axes[part.label]):
                if not np.allclose([*xy, radius, *direction], [0, y, expected_radius, 0, 0, 1], atol=1e-8, rtol=0):
                    raise ValueError("STEP axis or radius mismatch")
            vertices, faces = part.tessellate(tolerance, angle)
            mesh = trimesh.Trimesh(np.array([tuple(v) for v in vertices])/1000, faces)
            scene.add_geometry(mesh, node_name=part.label, geom_name=part.label)
        blob = scene.export(file_type="glb")
        decoded = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        if set(decoded.graph.nodes_geometry) != {"dowel-plate", "dowel-0", "dowel-1"}:
            raise ValueError("STEP names not preserved")
        transform, key = decoded.graph["dowel-plate"]
        plate_mesh = decoded.geometry[key].copy().apply_transform(transform).apply_scale(1000)
        for i, y in enumerate((-30.04, 30.04)):
            pose, key = decoded.graph[f"dowel-{i}"]
            center = decoded.geometry[key].copy().apply_transform(pose).bounds.mean(axis=0)*1000
            if not np.allclose(center, [0,y,0], atol=.2, rtol=0):
                raise ValueError("Unexpected pin placement")
        (directory/f"dowel-{name}.glb").write_bytes(blob)
        result["trials"].append(dict(name=name, glb_sha256=sha256(blob).hexdigest(),
                                     tolerance_mm=tolerance, angle_rad=angle,
                                     plate_triangles=len(plate_mesh.faces), margins_um=margins(plate_mesh),
                                     negative_control_um=margins(plate_mesh,60.12)))
    (directory/"measurements.json").write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+"\n")
    with ZipFile(directory/"dowel-pair.zip", "w") as archive:
        for path in (step, directory/"dowel-fine.glb", directory/"dowel-coarse.glb", directory/"measurements.json"):
            archive.writestr(ZipInfo(path.name), path.read_bytes(), compress_type=ZIP_DEFLATED)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output",type=Path)
    print(json.dumps(build(parser.parse_args().output),indent=2))
