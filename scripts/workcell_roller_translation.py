"""Fit a bounded X translation and a free height to WEB 400 roller patches."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull

from scripts import workcell_roller_shift as prior
from scripts.workcell_roller_export import load, sample
from scripts.measure_roller_visibility import first_hits

PARENT = "7841eb5d2239c7768901da99f43a5aa2d77d99559cf60a77c908bc38412d59d5"


def solve(profile, x, y, bound=2.):
    # On each interval the residuals are affine. Their range is piecewise
    # linear with extrema at endpoints or pairwise line intersections.
    u, v = profile.T
    if x.min()-bound < u[0] or x.max()+bound > u[-1]:
        raise ValueError("Shift outside source profile")
    breaks = np.unique(np.clip(x[:, None] - u, -bound, bound))
    def residual(t):
        return y - np.interp(x-t, u, v)
    trials = list(breaks)
    i, j = np.triu_indices(len(x), 1)
    for a, b in zip(breaks[:-1], breaks[1:]):
        left, right = residual(a), residual(b)
        p, q = left[i]-left[j], right[i]-right[j]
        cross = (p*q < 0)
        trials.extend(a+(b-a)*p[cross]/(p[cross]-q[cross]))
    shift = min(trials, key=lambda t: (np.ptp(residual(t)), abs(t)))
    errors = residual(shift)
    return float(shift), float((errors.max()+errors.min())/2), float(np.ptp(errors)/2)


def patches(directory):
    raw = (prior.ROOT / "workcell-roller-shift-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed shift results")
    hashes = json.loads((prior.ROOT / "workcell-web-400.json").read_bytes())["geometry"]
    def scene(file, key):
        data = (directory / file).read_bytes()
        if sha256(data).hexdigest() != hashes[key]["sha256"]:
            raise ValueError("Changed workcell")
        return load(data)
    source = scene("workcell.glb", "source")
    target = scene("workcell_glb.low.glb", "export")
    x = np.repeat([-1.,0.,1.,-8.,-4.,4.,8.], 3)
    z = np.tile([-1.,0.,1.], 7)
    offsets = np.column_stack((x,z))/1000
    for ref in json.loads(raw)["cases"]:
        i = ref["roller"]
        name = f"roller-{i:02d}"
        origin = .05*i
        mesh = source.geometry[name]
        xy = mesh.vertices[:, :2]
        hull = ConvexHull(xy)
        top = xy[hull.vertices]
        top = top[top[:, 1] > .78]
        profile = (top[top[:,0].argsort()] - [origin, .78])*1000
        # Verify the source interpolation against direct rays on each segment.
        u = np.linspace(-10., 10., 101)
        for dz in (-1., 0., 1.):
            h, _ = first_hits([(name, mesh)], 1, 1, origin+u/1000, np.full_like(u,-.2+dz/1000))
            np.testing.assert_allclose((h-.78)*1000, np.interp(u, *profile.T), atol=1e-8, rtol=0)
        depth, owners = sample(target, points=[(name, origin, -.2)], offsets=offsets)
        expected = name + ("_1" if ref["suffix_only"] else "")
        if not np.all(owners == expected):
            raise ValueError("Unexpected roller patch")
        y = (depth[0]-.78)*1000
        flat = np.ptp(y[:9]-np.interp(x[:9], *profile.T))/2
        if abs(flat-ref["body"]["residual_mm"]) > 1e-8:
            raise ValueError("Changed zero-shift fit")
        yield ref, xy[hull.vertices] * 1000 - [origin*1000, 780.], profile, x, y, z


def study(directory):
    rows = []
    for ref, _, profile, x, y, z in patches(directory):
        i = ref["roller"]
        dx, dy, peak = solve(profile,x[:9],y[:9])
        joint = solve(profile,x,y)
        errors = y - np.interp(x-dx,*profile.T) - dy
        rows.append(dict(roller=i,suffix_only=ref["suffix_only"],dx_mm=dx,dy_mm=dy,
                         training_peak_mm=peak,held_out_peak_mm=float(abs(errors[9:]).max()),
                         joint_refit_peak_mm=joint[2], residuals_mm=errors.tolist()))
    return dict(schema="daedalus.roller_translation.v1",parent_sha256=PARENT,cases=rows,
                x_mm=x.tolist(),z_mm=z.tolist(),scope="Static WEB 400. Fit source upper polygon "
                "within ±2 mm X and free Y on nine central rays, then freeze for twelve outer rays. "
                "Separate all-ray refit for feasibility. World coordinates without bench subtraction. No rotation or axis estimate.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
