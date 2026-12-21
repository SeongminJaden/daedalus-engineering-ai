"""Sweep equal-count lateral grids over one period at 1/32 mm resolution."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import workcell_probe_rays as probe

PARENT = "7b30f8fab75b52dc6874f8ba269e6e7016e351ba8d0641384e8d8e664bc3b8da"
OFFSETS = np.arange(-64,64)/32


def sweep(lines, rows, step):
    phases = []
    for phase in range(step):
        offsets = OFFSETS[phase::step]
        outcome = probe.screen(lines[:,phase::step], rows, 1, 0, offsets=offsets)
        phases.append(outcome["original"]["missed_x_mm"])
    return dict(pitch_mm=step/32, rays_per_row=len(offsets), missed_x_mm_by_phase=phases)


def study(export):
    baseline = probe.archive("workcell-web-400-probe-rays.json", PARENT)
    prior = probe.archive("workcell-web-400-probe-standoff.json", baseline["parent_sha256"])
    identity,_ = probe.inputs()
    cases = {}
    for key,path in (("source",probe.ROOT/"complex-workcell-001.glb"),("export",export)):
        rows = prior["cases"][key]
        lines = probe.rays(probe.scene(path,identity["sha256"][key])*1000, OFFSETS)
        cases[key] = [sweep(lines,rows,step) for step in (32,16,8,4,2,1)]
        for reference,trial in zip(baseline["cases"][key][1:6],cases[key]):
            if reference["original"]["missed_x_mm"] != trial["missed_x_mm_by_phase"][0]:
                raise ValueError("Dropping the positive boundary changed the aligned control")
    return dict(schema="daedalus.probe_phase.v1",parent_sha256=PARENT,cases=cases,
                phase_step_mm=1/32, scope="Offsets start at -2 mm plus phase index / 32 mm "
                "and stop before +2 mm. One X row. Corrected paths checked for false positives.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
