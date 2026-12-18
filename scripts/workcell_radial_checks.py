"""Replay two withheld radial markers against archived fits, without refitting."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.workcell_radial_pair import ORIGIN, RADIUS, ROOT, alternate, invert

ARCHIVE = ROOT / "workcell-radial-validation-v1.json"
RADII = (.25, .95)


def replay(raw):
    data = json.loads(raw)
    if (data["schema"] != "daedalus.workcell_radial_validation.v1"
            or data["truth_um"] != [-40., -100., 100.] or data["validation_radius"] != RADII[0]):
        raise ValueError("Expected seventh-degree radial validation archive")
    markers = ORIGIN + np.column_stack((RADII, np.zeros(2))) * RADIUS
    pairs = [[x, x*s] for x in data["validation_noise_um"] for s in ((1, -1) if x else (1,))]
    cases = []
    for index, row in enumerate(data["cases"]):
        residuals = []
        for noise in pairs:
            measured = alternate(markers)
            measured[:, 0] += np.array(noise) * 1e-6
            corrected = invert(measured, row["coefficients_um"])
            residuals.append(((corrected - markers)[:, 0] * 1e6).tolist())
        cases.append(dict(fit_index=index, residuals_um=residuals))
    return dict(schema="daedalus.workcell_radial_checks.v1",
                input_sha256=hashlib.sha256(raw).hexdigest(), radii=RADII,
                noise_pairs_um=pairs, cases=cases, scope="Signed X residuals in two synthetic checks per archived fit. "
                "Noise pairs share the same calibration and commands.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, default=ARCHIVE)
    print(json.dumps(replay(parser.parse_args().archive.read_bytes()), indent=2, allow_nan=False))
