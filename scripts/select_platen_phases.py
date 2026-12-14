"""Select a smallest set of common angles that reproduces every affected placement."""
from functools import lru_cache
import json
from pathlib import Path


def select(rows, *, neighbors=False):
    n = rows[0]["full"]["samples"]
    masks = [0] * n
    choices = []
    for i, row in enumerate(rows):
        hits = set(row["majority_steps"])
        if row["full"]["samples"] != n or not hits <= set(range(n)):
            raise ValueError("Expected one common angular grid")
        if neighbors:
            hits = {j for j in hits if (j-1) % n in hits and (j+1) % n in hits}
        if not hits:
            raise ValueError(f"No qualifying angle for placement {row['center']}")
        choices.append(sorted(hits))
        for j in hits:
            masks[j] |= 1 << i

    @lru_cache(None)
    def cover(remaining):
        if not remaining:
            return ()
        # Any cover must include an angle for this row. Try all of them.
        rare = min((hits for i, hits in enumerate(choices) if remaining & (1 << i)), key=len)
        trials = (tuple(sorted((j, *cover(remaining & ~masks[j])))) for j in rare)
        return min(trials, key=lambda t: (len(t), t))

    steps = cover((1 << len(rows))-1)
    return [dict(degrees=j*360/n, centers=[r["center"] for i, r in enumerate(rows) if j in choices[i]])
            for j in steps]


if __name__ == "__main__":
    data = Path("docs/physical_ai/workcell-web-400-platen-phase.json")
    rows = json.loads(data.read_text())["all_triplets"]["decoded"]
    print(json.dumps(dict(single=select(rows), adjacent=select(rows, neighbors=True))))
