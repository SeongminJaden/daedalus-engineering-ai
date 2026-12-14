"""Test individual load intervals rather than their outer bounds at center 12."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def closest(source, web, error):
    """Find the minimum signed clearance between intervals of two load sets."""
    if not 0 <= error < 1 or any(v.size == 0 or not np.isfinite(v).all() for v in (source, web)):
        raise ValueError("Expected nonempty finite load sets and bounded error")
    # The midpoint grows monotonically with load. Compare each WEB interval
    # to the source interval immediately below and above it in that order.
    a, b = source.ravel(), web.ravel()
    order = np.argsort(a)
    pos = np.searchsorted(a[order], b)
    candidates = order[np.clip(np.stack((pos-1, pos)), 0, len(a)-1)]
    low = np.minimum(a[candidates], b)
    high = np.maximum(a[candidates], b)
    gaps = (high-error)/(1+error) - (low+error)/(1-error)
    k, j = np.unravel_index(gaps.argmin(), gaps.shape)
    return float(gaps[k,j]), int(candidates[k,j]), int(j)


def evaluate(ticks, source, web, error):
    codes = (ticks[:, None]+np.arange(-2, 3)+2)//5
    overlap, matched = [], []
    matched_gap = np.inf
    witness = None
    for code in np.unique(codes):
        idx = np.flatnonzero((codes == code).any(axis=1))
        src, out = source[:,idx], web[:,idx]
        gap, i, j = closest(src, out, error)
        if gap <= 0:
            overlap.append(int(code))
        paired = min(closest(a, b, error)[0] for a,b in zip(src, out, strict=True))
        matched_gap = min(matched_gap, paired)
        if paired <= 0:
            matched.append(int(code))
        if witness is None or gap < witness["gap"]:
            witness = dict(code_deg=float(code/200), gap=gap,
                           source_phase=i//len(idx), source_deg=float(ticks[idx[i%len(idx)]]/1000),
                           web_phase=j//len(idx), web_deg=float(ticks[idx[j%len(idx)]]/1000),
                           source_share=float(src.flat[i]), web_share=float(out.flat[j]))
    return dict(code_count=len(np.unique(codes)), overlapping_codes=len(overlap),
                ambiguous_angles=int(np.isin(codes, overlap).any(axis=1).sum()),
                matched_phase_overlaps=len(matched), matched_gap=matched_gap, witness=witness)


def measure(data, evaluator=evaluate, *, phase_grid=None):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("phase-readback", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    center = 12
    group = slice(center-1, center+2)
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != hashes[key]["sha256"] or len(hulls[key]["xy_mm"]) != len(axes):
            raise ValueError("Mismatched profile set")
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"][group]))
    cases = [r for r in prior["results"] if r["center"] == center and r["step_deg"] >= 7.5]
    shifts = prior["neighbor_shifts_deg"] if phase_grid is None else phase_grid
    ticks = np.asarray([round(r["command_deg"]*1000) for r in cases[-1]["commands"]])[:,None]+np.arange(-25,26)
    samples, ids = np.unique(ticks.ravel(), return_inverse=True)
    traces = {key: [] for key in profiles}
    results = []
    for case in cases:
        count = sum(max(map(abs, pair)) <= case["step_deg"] for pair in shifts)
        for left,right in shifts[len(traces["source"]):count]:
            offsets = np.array(case["base_offsets_deg"]) + [left,0,right]
            settings = dict(prior["settings"], offsets_deg=offsets)
            for key, lanes in profiles.items():
                values = curve(lanes, axes[group], samples/1000, settings)
                traces[key].append(values[ids].reshape(ticks.shape))
        commands = []
        for k, t in enumerate(ticks):
            src, web = (np.asarray(traces[key])[:,k] for key in ("source","decoded"))
            summary = evaluator(t, src, web, prior["channel_error"])
            commands.append(dict(command_deg=float(t[25]/1000), **summary))
        results.append(dict(step_deg=case["step_deg"], phase_count=count, commands=commands))
    result = dict(job=prior["job"], center=center, channel_error=prior["channel_error"], results=results)
    if phase_grid is not None:
        result["neighbor_shifts_deg"] = shifts
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
