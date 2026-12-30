"""Replay static thread clearances in the archived Greneta OBJ."""
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import trimesh
from scipy.spatial import cKDTree

from scripts.audit_web_threaded_fixture import radial_hits
from scripts.prepare_web_threaded_fixture import LENGTH, STATIONS, digest


def obj_parts(path):
    if digest(path.read_bytes()) != 'eb3c2a66aa5aa0b78d61cc736df2424dd9354949b814feef3b1735fa13986104':
        raise ValueError('Unexpected delivery')
    with ZipFile(path) as archive:
        obj = archive.read('threaded-workcell.obj').decode()
    offset = 0
    parts = {}
    for block in obj.split('\no ')[1:]:
        name = block.split('\n', 1)[0]
        lines = block.splitlines()
        vertices = np.array([s.split()[1:4] for s in lines if s.startswith('v ')], float)
        faces = np.array([[int(c.split('/')[0]) for c in s.split()[1:]]
                          for s in lines if s.startswith('f ')]) - offset - 1
        if faces.min() < 0 or faces.max() >= len(vertices) or name in parts:
            raise ValueError('Unexpected OBJ indexing')
        parts[name] = trimesh.Trimesh(vertices, faces, process=False)
        offset += block.count('\nv ')
    return parts


def corner_error(source, delivered):
    """Match unique nearest centroids and retain orientation under cyclic shifts."""
    if source.shape != delivered.shape:
        raise ValueError('Face count mismatch')
    _, indices = cKDTree(delivered.mean(axis=1)).query(source.mean(axis=1))
    if len(np.unique(indices)) != len(source):
        raise ValueError('Ambiguous centroid pairing')
    matched = delivered[indices]

    def normals(t):
        return np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])

    if np.any((normals(source) * normals(matched)).sum(axis=1) <= 0):
        raise ValueError('Reversed, perpendicular or degenerate face')
    errors = [np.abs(source - np.roll(matched, shift, axis=1)).max(axis=(1, 2))
              for shift in range(3)]
    return float(np.min(errors, axis=0).max())


def gaps(parts):
    angles = (np.arange(64)+.37)*2*np.pi/64
    rows = []
    for i, center in enumerate(STATIONS):
        for fraction in (.2, .5, .8):
            y = .75 + LENGTH*fraction
            a, b = [radial_hits(parts[f'thread-{kind}-{i}'], y, np.array(center), angles)
                    for kind in ('screw', 'nut')]
            rows.append([min(n)-max(s) for s, n in zip(a, b, strict=True)])
    return np.array(rows)*1000


if __name__ == '__main__':
    source, archive = map(Path, sys.argv[1:])
    if digest(source.read_bytes()) != '67ab9c59b432c1365fbc2ed7e5ac5c4ab772fffe3fff0a92603e2e60988051fa':
        raise ValueError('Unexpected source')
    scene = trimesh.load_scene(source, process=False)
    parts = obj_parts(archive)
    if set(parts) != set(scene.graph.nodes_geometry):
        raise ValueError('Assembly inventory mismatch')
    original = {}
    for name in parts:
        pose, key = scene.graph[name]
        original[name] = scene.geometry[key].copy().apply_transform(pose)
    errors = {name: corner_error(original[name].triangles, part.triangles)
              for name, part in parts.items()}
    print('objects', len(parts), 'faces', sum(len(m.faces) for m in parts.values()),
          'max coordinate error micrometres', max(errors.values())*1e6)
    ref, got = gaps(original), gaps(parts)
    print('minima mm', ref.min(), got.min(), 'max change micrometres', abs(ref-got).max()*1000)
    print('sign changes', np.count_nonzero(np.sign(ref) != np.sign(got)))
