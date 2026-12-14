"""Vary applied load at the closest known-load encoder code in job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid, minimum_error


def measure(data):
    archive = json.loads((data / "workcell-web-400-force-channels.json").read_text())
    anchor = min(archive["results"][-1]["rows"], key=lambda r: r["error"])
    window = anchor["command_deg"], anchor["code_deg"]
    scales = (.998, .999, 1., 1.001, 1.002)
    prior, ticks, loads = force_grid(data, scales, window)
    angles = ticks[0]/1000
    limit = prior["channel_error"]
    for grid in loads.values():
        np.testing.assert_allclose(grid.sum(axis=-1), scales*np.ones(grid.shape[:-1]),
                                   atol=1e-10, rtol=0)

    def witness(grid, idx, scale):
        return dict(load_ratio=scale, phase=idx//len(angles),
                    angle_deg=float(angles[idx%len(angles)]), forces=grid[idx].tolist())

    rows = []
    for i, source in enumerate(scales):
        a = loads["source"][:,0,:,i,:].reshape(-1,3)
        for j, web in enumerate(scales):
            b = loads["decoded"][:,0,:,j,:].reshape(-1,3)
            r = minimum_error(a,b)
            if source == web == 1:
                np.testing.assert_allclose(r["error"], anchor["error"], atol=1e-12, rtol=0)
            rows.append(dict(error=r["error"], overlap=r["error"] <= limit,
                             source=witness(a,r["source"],source),
                             web=witness(b,r["web"],web), shared=r["shared"]))
    return dict(job=prior["job"], center=prior["center"], command_deg=window[0],
                code_deg=window[1], angles_deg=angles.tolist(), channel_error=limit,
                phase_count=len(prior["neighbor_shifts_deg"]), rows=rows)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
