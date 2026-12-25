"""Measure frozen versus adapted cascade support on a declared synthetic grid."""
import itertools
import json
from collections import Counter

import numpy as np

from . import embodiment_tooling_stop_adapter as study

panel, source = study.panel, study.source
ARCHIVE = study.ARCHIVE.with_name("embodiment-adapter-coverage-v1.json")
ADAPTER_SHA = "cabf9b1f08b9f63ee74ab16b110e6e1e62fa2e384b3703124567518002b32c9a"
ORIGIN = [.330, .115, .090]
GRID_MM = (-24, -16, -8, 0, 8, 16, 24)


def audit():
    pin = source.radial.previous.pinned
    adapted = pin(study.ARCHIVE, ADAPTER_SHA)
    original = pin(panel.cube.ARCHIVE, panel.focus.gasket.replay.SHA)
    _, _, _, _, face = panel.focus.gasket.sealed_inputs()
    docs = {name: pin(ARCHIVE.with_name(name), sha) for name, sha in face["sources"].items()}
    model = adapted["model"]
    if (source.digest(model) != adapted["model_sha256"] or
            model["parent_sha256"] != original["model_sha256"] or
            face["policy_sha256"] != source.digest(docs[panel.axis.ARCHIVE.name]["model"])):
        raise ValueError("Inconsistent frozen or adapted policy")
    radial = docs[source.radial.ARCHIVE.name]["model"]
    lateral = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    octant = docs[panel.axis.learned.ARCHIVE.name]["model"]
    axial_model = docs[panel.axis.ARCHIVE.name]["model"]
    counts, rows = Counter(), []
    tool = np.array(ORIGIN)
    for mm in itertools.product(GRID_MM, repeat=3):
        if mm == (0, 0, 0):
            continue
        goal = tool + np.array(mm)/1000
        base = panel.axis.learned.adapter.infer(radial, lateral, tool, goal)
        first = panel.axis.learned.infer(base, octant, tool, goal)
        axial = panel.axis.learned.infer(first, axial_model, tool, goal)
        if axial is not first and axial["command_m"] is not None:
            axial = dict(axial, branch="axis_augmented_linear")
        frozen = panel.cube.extend(axial, original["model"], tool, goal)
        extended = panel.cube.extend(frozen, model, tool, goal)
        before, after = frozen["command_m"] is not None, extended["command_m"] is not None
        if before and (not after or extended["command_m"] != frozen["command_m"]):
            raise ValueError("Adaptation changed a supported baseline command")
        key = "preserved" if before else "added" if after else "abstained"
        counts[key] += 1
        rows.append(dict(delta_mm=mm, outcome=key, frozen_branch=frozen.get("branch"),
                         adapted_branch=extended.get("branch")))
    return dict(schema="daedalus.adapter_coverage.v1", source_sha256=ADAPTER_SHA,
                model_sha256=adapted["model_sha256"], origin_m=ORIGIN, grid_mm=GRID_MM,
                counts=dict(counts), rows=rows,
                scope="Diagnostic of the cascade on a fixed synthetic displacement grid at one origin. "
                      "No training, independent task success, dynamic feasibility or hardware is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
