"""Test one contiguous foreground return on the four-spoke workcell camera."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.replay_workcell_yaw_context import sample_spokes


def foreground_trials(templates, observed, true_index):
    starts, ends = np.triu_indices(observed.shape[1])
    original_errors = (templates != observed).sum(axis=(1, 2))
    correct = ties = wrong = wrong_exact = 0
    shortest = {"wrong": None, "exact": None}
    for spoke in range(4):
        before = (templates[:, spoke] != observed[spoke]).astype(int)
        after = (~templates[:, spoke]).astype(int)
        prefix = np.pad(np.cumsum(after-before, axis=1), ((0, 0), (1, 0)))
        scores = original_errors[:, None] + prefix[:, ends+1] - prefix[:, starts]
        minimum = scores.min(axis=0)
        unique = (scores == minimum).sum(axis=0) == 1
        true_wins = scores[true_index] == minimum
        wrong_ids = np.flatnonzero(unique & ~true_wins)
        correct += int(np.count_nonzero(unique & true_wins))
        ties += int(np.count_nonzero(~unique))
        wrong += len(wrong_ids)
        wrong_exact += int(np.count_nonzero(unique & ~true_wins & (minimum == 0)))
        for kind, ids in (("wrong", wrong_ids), ("exact", wrong_ids[minimum[wrong_ids] == 0])):
            if not ids.size:
                continue
            i = ids[np.argmin(ends[ids]-starts[ids])]
            length = int(ends[i]-starts[i]+1)
            if shortest[kind] is None or length < shortest[kind]["samples"]:
                corrupted = observed.copy()
                corrupted[spoke, starts[i]:ends[i]+1] = True
                direct = (templates != corrupted).sum(axis=(1, 2))
                if not np.array_equal(direct, scores[:, i]):
                    raise ValueError("Foreground witness failed direct replay")
                shortest[kind] = dict(spoke=spoke, first_radius_mm=5*int(starts[i]+1),
                                last_radius_mm=5*int(ends[i]+1), samples=length,
                                winner=int(direct.argmin()), winner_errors=int(direct.min()),
                                true_errors=int(direct[true_index]))
    return dict(unique_correct=correct, tied=ties, unique_wrong=wrong,
                exact_unique_wrong=wrong_exact, shortest_wrong=shortest["wrong"], shortest_exact_wrong=shortest["exact"])


def replay(geometry, evidence):
    prior = json.loads((evidence / "workcell-web-400-joint-tray-yaw.json").read_text())
    radii = np.arange(5, 601, 5)/1000
    rows = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != prior["mesh_sha256"][name]:
            raise ValueError("Expected archived workcell geometry")
        parts = trimesh.load_scene(path, process=False).dump()
        if name == "workcell.glb":
            refs = [sample_spokes(parts, 8., radii, x) for x in prior["tray_centers_x_m"]]
            templates = np.array([np.roll(ref, -k, axis=0) for ref in refs for k in range(4)])
        for tray, x in enumerate(prior["tray_centers_x_m"]):
            observed = sample_spokes(parts, 98., radii, x)
            rows.append(dict(mesh=name, tray=tray, **foreground_trials(templates, observed, 4*tray+1)))
    return dict(job=400, mesh_sha256=prior["mesh_sha256"], true_yaw_deg=98, pitch_mm=5,
                winner_index="4 * tray + index in (8, 98, 188, 278) degrees", rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("geometry", "evidence"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence), indent=2))
