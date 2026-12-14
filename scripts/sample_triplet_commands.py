"""Compare uniform schedules with an interval cover of job 400 WEB load peaks."""
import json
from pathlib import Path

import numpy as np

from scripts.sweep_half_turn import curve


def runs(mask):
    """Circular runs of consecutive positive commands, including across zero."""
    if mask.all():
        return [list(range(len(mask)))]
    result = []
    for start in np.flatnonzero(mask & ~np.roll(mask, 1)):
        run = []
        j = int(start)
        while mask[j]:
            run.append(j)
            j = (j + 1) % len(mask)
        result.append(run)
    return result


def cover(intervals, size):
    """Try every witness in the shortest interval, then stab by earliest finish."""
    if not intervals:
        return []
    def anchored(first):
        remaining = sorted(((run[-1]-first) % size, (run[0]-first) % size)
                           for run in intervals if first not in run)
        hits = [0]
        for end, start in remaining:
            if start > hits[-1]:
                hits.append(end)
        return sorted((first + h) % size for h in hits)
    return min(map(anchored, min(intervals, key=len)), key=lambda h: (len(h), h))


def schedule(episodes, size):
    intervals = [row["indices"] for row in episodes]
    chosen = cover(intervals, size)
    if any(not set(chosen).intersection(run) for run in intervals):
        raise ValueError("Missed episode")
    plans = []
    for stride in (2, 4, 5, 10, 20, 30):
        trials = []
        for offset in range(stride):
            hits = [row for row in episodes if any(j % stride == offset for j in row["indices"])]
            trials.append(dict(offset_deg=offset/2, episodes=len(hits),
                               centers=len({r["center"] for r in hits})))
        plans.append(dict(step_deg=stride/2, samples=size//stride, trials=trials))
    return dict(uniform=plans, cover_deg=[j/2 for j in chosen])


def replay_witnesses(episodes, chosen, hulls, axes, settings):
    reports = []
    for bias in (-.1, -.05, 0., .05, .1):
        counts = dict(source=0, decoded=0)
        for row in episodes:
            i = row["center"]
            group = slice(i-1, i+2)
            trials = [j/2 + bias for j in row["stable_indices"] if j in chosen]
            for key in counts:
                lanes = list(map(np.asarray, hulls[key]["xy_mm"][group]))
                shares = curve(lanes, axes[group], trials, settings)
                counts[key] += int(max(shares) > .5)
        reports.append(dict(bias_deg=bias, **counts))
    return reports


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    prior, hulls, hashes = map(read, ("triplet-transfer", "roller-hulls", "stiffness"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    if prior["samples"] != 720 or any(hulls[k]["sha256"] != hashes[k]["sha256"]
                                      or len(hulls[k]["xy_mm"]) != len(axes)
                                      for k in ("source", "decoded")):
        raise ValueError("Mismatched export or grid")
    angles = np.arange(720)/2
    episodes = []
    robust = []
    for row in prior["results"]:
        i = row["center"]
        group = slice(i-1, i+2)
        profiles = list(map(np.asarray, hulls["decoded"]["xy_mm"][group]))
        shares = curve(profiles, axes[group], angles, prior["settings"])
        mask = shares > .5
        if mask.sum() != row["counts"]["web"] or abs(shares.max()-row["peak"]["web"]) > 1e-10:
            raise ValueError("Archived grid mismatch")
        for run in runs(mask):
            sides = [curve(profiles, axes[group], angles[run]+bias, prior["settings"])
                     for bias in (-.1, .1)]
            stable = [j for j, a, b in zip(run, *sides, strict=True) if min(a, b) > .5]
            if stable:
                if any((a+1) % len(angles) != b for a, b in zip(stable, stable[1:])):
                    raise ValueError("Noncontiguous bias screen")
                robust.append(stable)
            episodes.append(dict(center=i, indices=run, peak=float(shares[run].max()),
                                 stable_indices=stable))
    if len(robust) != len(episodes):
        raise ValueError("At least one episode has no command stable at both offsets")
    chosen = set(cover(robust, len(angles)))
    replay = replay_witnesses(episodes, chosen, hulls, axes, prior["settings"])
    return dict(job=prior["job"], settings=prior["settings"], step_deg=.5,
                episodes=episodes, stable_cover_deg=[j/2 for j in sorted(chosen)], replay=replay,
                **schedule(episodes, len(angles)))


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
