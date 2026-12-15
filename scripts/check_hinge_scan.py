"""Check whether a height gate identifies the right bushing during a hinge sweep."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_hinge_datum import replay
from scripts.measure_roller_visibility import first_hits


def track(path, angles):
    vertices, end = replay(path)
    pivot = trimesh.load_scene(path, process=False).graph["hinge"][0]
    np.testing.assert_allclose(pivot[:3,:3], np.eye(3), atol=1e-9)
    tip = vertices[np.isclose(vertices[:,0], vertices[:,0].max())].mean(axis=0)
    x, z = (tip-pivot[:3,3])[:2]
    c, s = np.cos(angles), np.sin(angles)
    centers = np.column_stack((c*x-s*z, s*x+c*z)) + pivot[:2,3]
    np.testing.assert_allclose(centers[-1], end[:2]/1000, atol=1e-9)
    return centers + [.145, -.620]


def classify(height, owners):
    target = (owners == "bushing-1-4").all(axis=1)
    accepted = (np.abs(height-.787) <= .0005).all(axis=1)
    wrong = accepted & ~target
    return dict(all_target=int(target.sum()), accepted=int(accepted.sum()),
                false_accepts=int(wrong.sum()), rejected_target=int((target & ~accepted).sum()),
                wrong_parts=sorted(set(owners[wrong].ravel())-{"bushing-1-4"}))


def study(root, recovery=False):
    prior = json.loads(Path("docs/physical_ai/hinge-web-413-workcell.json").read_text())
    def checked(folder, name):
        path = root/folder/name
        if hashlib.sha256(path.read_bytes()).hexdigest() != prior["sha256"][name]:
            raise ValueError(f"Unexpected input {name}")
        return path

    angles = np.deg2rad(np.linspace(0, 90, 361))
    hinges = ["right-hinge.glb", "right-hinge.low.glb"]
    paths = [track(checked("hinge-datum-001", name), angles) for name in hinges]
    if recovery:
        from tempfile import TemporaryDirectory
        from scripts.restore_hinge_datum import restore

        with TemporaryDirectory() as directory:
            restored = Path(directory)/"restored.glb"
            restore(*(checked("hinge-datum-001", name) for name in hinges), restored)
            digest = hashlib.sha256(restored.read_bytes()).hexdigest()
            expected = json.loads(Path("docs/physical_ai/hinge-web-413-restored.json").read_text())
            if digest != expected["sha256"][restored.name]:
                raise ValueError("Unexpected restored mesh")
            corrected = track(restored, angles)
        prior["sha256"][restored.name] = digest
        # Pivot translation d changes the rotated point by (I-R)d.
        displacement = np.column_stack((1-np.cos(angles), -np.sin(angles)))
        errors = (0, -5, 5, -10, 10, -20, 20)
        hinges = [f"CAD {d:+d} mm" for d in errors]
        paths = [corrected + displacement*d/1000 for d in errors]
    grid = np.array([(x,z) for x in (-1,0,1) for z in (-1,0,1)])*.001
    samples = []
    for cell in ("workcell.glb", "decoded.glb"):
        scene = trimesh.load_scene(checked("complex-workcell-001", cell), process=False)
        for hinge, centers in zip(hinges, paths):
            x,z = (centers[:,None,:]+grid).transpose(2,0,1)
            parts = []
            for mesh in scene.dump():
                lo,hi = mesh.bounds
                if hi[0]>=x.min() and lo[0]<=x.max() and hi[2]>=z.min() and lo[2]<=z.max():
                    parts.append((mesh.metadata["name"],mesh))
            height,owners = first_hits(parts,1,1,x,z)
            row = classify(height,owners)
            error = np.abs(height-.787).max(axis=1)*1000
            neighbor = (owners=="bushing-1-1").all(axis=1)
            row["neighbor_stops_deg"] = (np.flatnonzero(neighbor & (error<=.5))/4).tolist()
            row["best_neighbor_error_mm"] = float(error[neighbor].min()) if neighbor.any() else None
            row["closed_error_mm"] = float(error[0])
            hit = (owners=="bushing-1-4").all(axis=1)
            row["first_loss_deg"] = float(np.flatnonzero(~hit)[0]/4) if not hit.all() else None
            row["missed_rays"] = int((~np.isfinite(height)).sum())
            samples.append(dict(cell=cell,hinge=hinge,**row))
    return dict(sha256=prior["sha256"],step_deg=.25,stops=len(angles),samples=samples)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recovery",action="store_true",help="Rebase the hinge and perturb its X datum")
    print(json.dumps(study(Path("artifacts/beta"),parser.parse_args().recovery),indent=2,allow_nan=False))
