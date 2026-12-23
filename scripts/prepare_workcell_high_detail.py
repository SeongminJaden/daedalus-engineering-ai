"""Create a higher-resolution bushing variant of the registered synthetic workcell."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

SOURCE = Path('docs/physical_ai/complex-workcell-001.glb')
SOURCE_SHA256 = '7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b'
SECTIONS = 512
PROFILE_MM = [(11,0),(26,0),(27,1),(27,6),(26,7),(20,7),(19,8),(19,40),(18,41),(11,41),(10,40),(10,1),(11,0)]
Y_UP = np.array([[1,0,0,0],[0,0,1,0],[0,-1,0,0],[0,0,0,1]], dtype=float)


def build(source=SOURCE, output_dir=Path('docs/physical_ai')):
    source = Path(source)
    source_bytes = source.read_bytes()
    source_hash = hashlib.sha256(source_bytes).hexdigest()
    if source_hash != SOURCE_SHA256:
        raise ValueError('Source does not match registered complex-workcell-001')
    scene = trimesh.load_scene(source, file_type='glb', process=False)
    if len(scene.graph.nodes_geometry) != 147 or len(scene.geometry) != 147:
        raise ValueError('Unexpected source workcell structure')
    bushing_names = sorted(n for n in scene.graph.nodes_geometry if n.startswith('bushing-'))
    if len(bushing_names) != 36:
        raise ValueError('Expected the registered 36-part bushing array')
    centers = {}
    before = {}
    unchanged = {}
    for node in bushing_names:
        transform, geom_name = scene.graph[node]
        mesh = scene.geometry[geom_name]
        centers[node] = mesh.bounds.mean(axis=0)
        before[node] = len(mesh.faces)
        if not np.allclose(transform, np.eye(4)):
            raise ValueError(f'Non-identity transform for {node}')
    bushing_set = set(bushing_names)
    for node in scene.graph.nodes_geometry:
        if node in bushing_set:
            continue
        _, geom_name = scene.graph[node]
        mesh = scene.geometry[geom_name]
        unchanged[node] = (mesh.vertices.copy(), mesh.faces.copy())
    profile = np.asarray(PROFILE_MM, dtype=float) / 1000
    high = trimesh.creation.revolve(profile, sections=SECTIONS)
    high.apply_transform(Y_UP)
    for node in bushing_names:
        transform, geom_name = scene.graph[node]
        mesh = high.copy()
        mesh.apply_translation(centers[node] - mesh.bounds.mean(axis=0))
        mesh.visual.vertex_colors = [167, 180, 192, 255]
        scene.geometry[geom_name] = mesh
    blob = scene.export(file_type='glb')
    checked = trimesh.load_scene(io.BytesIO(blob), file_type='glb', process=False)
    if len(checked.graph.nodes_geometry) != 147 or len(checked.geometry) != 147:
        raise ValueError('Node count changed on round trip')
    for node, (vertices, faces) in unchanged.items():
        _, geom_name = checked.graph[node]
        mesh = checked.geometry[geom_name]
        if not np.array_equal(mesh.vertices, vertices) or not np.array_equal(mesh.faces, faces):
            raise ValueError(f'Non-bushing mesh changed: {node}')
    for node in bushing_names:
        t, geom_name = checked.graph[node]
        if len(checked.geometry[geom_name].faces) != 4 * before[node]:
            raise ValueError(f'Unexpected detail count in {node}')
        if not np.allclose(checked.geometry[geom_name].bounds, scene.geometry[geom_name].bounds, atol=1e-8):
            raise ValueError(f'Bounds changed in {node}')
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    glb_path = output_dir / 'complex-workcell-002.glb'
    glb_path.write_bytes(blob)
    manifest = dict(schema='daedalus.workcell.high_detail.v1', file=glb_path.name,
        sha256=hashlib.sha256(blob).hexdigest(), bytes=len(blob), source_file=source.name,
        source_sha256=source_hash, nodes=147, replaced_bushings=len(bushing_names),
        sections_per_bushing=SECTIONS, source_faces_per_bushing=sorted(set(before.values())),
        result_faces_per_bushing=len(high.faces), triangles_before=sum(len(m.faces) for m in trimesh.load_scene(source, process=False).geometry.values()),
        triangles_after=sum(len(m.faces) for m in checked.geometry.values()),
        maximum_radial_chord_sagitta_um_before=0.027*(1-np.cos(np.pi/128))*1e6,
        maximum_radial_chord_sagitta_um_after=0.027*(1-np.cos(np.pi/512))*1e6,
        method='Replace only the 36 lathed bushings with 512-section meshes from the same closed analytic profile; preserve centres, bounds and all other scene meshes.')
    (output_dir / 'complex-workcell-002.manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--output-dir', type=Path, default=Path('docs/physical_ai'))
    print(json.dumps(build(parser.parse_args().source, parser.parse_args().output_dir), indent=2))
