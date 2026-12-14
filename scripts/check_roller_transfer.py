"""Transfer the archived center-16 angle and share threshold to other triplets."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_stiffness import samples


def transfer(source, decoded, threshold):
    """Keep matched changes separate from separation of the two observed ranges."""
    if source.shape != decoded.shape or not source.size or not np.isfinite([source, decoded]).all():
        raise ValueError("Expected finite paired load fractions")
    change = decoded-source
    return dict(source_range=[float(source.min()), float(source.max())],
                decoded_range=[float(decoded.min()), float(decoded.max())],
                paired_delta_range=[float(change.min()), float(change.max())],
                increasing=bool(decoded.min() > source.max()),
                decreasing=bool(decoded.max() < source.min()),
                threshold_separates=bool(source.max() < threshold < decoded.min()))


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    study, record, hulls = map(read, ("share-gap", "stiffness", "roller-hulls"))
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    angle = study["selected_deg"]
    index = study["commands_deg"].index(angle)
    training = study["selection"]
    threshold = (training["source_maximum"][index]+training["decoded_minimum"][index])/2
    errors = sorted(training["errors_deg"]+study["validation"]["errors_deg"])
    result = dict(job=study["job"], selection_center=study["center"], degrees=angle,
                  threshold=threshold, errors_deg=errors, offsets_deg=record["offsets_deg"],
                  travel_mm=study["travel_mm"], stiffness_ratios=study["stiffness_ratios"])
    profiles = {}
    for key in ("source", "decoded"):
        if hulls[key]["sha256"] != study[key+"_sha256"]:
            raise ValueError("Mismatched mesh digests")
        result[key+"_sha256"] = hulls[key]["sha256"]
        profiles[key] = list(map(np.asarray, hulls[key]["xy_mm"]))
        if len(profiles[key]) != len(axes):
            raise ValueError("Profile count mismatch")
    selection = [errors.index(e) for e in training["errors_deg"]]
    rows = []
    for i in range(1, len(axes)-1):
        group = slice(i-1, i+2)
        def replay(key):
            return np.array([[r["share"] for r in samples(profiles[key][group], axes[group],
                round(angle+error, 2), record["offsets_deg"], study["travel_mm"],
                [study["stiffness_ratios"]])] for error in errors])
        source, decoded = replay("source"), replay("decoded")
        if i == study["center"] and (abs(source[selection].max()-training["source_maximum"][index]) > 1e-10
                                    or abs(decoded[selection].min()-training["decoded_minimum"][index]) > 1e-10):
            raise ValueError("Selection control changed")
        rows.append(dict(center=i, pairs=source.size, **transfer(source, decoded, threshold)))
    other = [row for row in rows if row["center"] != study["center"]]
    result["other_centers"] = {key: [row["center"] for row in other if row[key]]
                               for key in ("threshold_separates", "increasing", "decreasing")}
    return dict(result, placements=rows)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
