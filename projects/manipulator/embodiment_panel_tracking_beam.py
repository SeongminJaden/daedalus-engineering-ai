"""Paired achieved-state tracking and beam screen on two fixed authored panel corners."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_authored_panel_standoff as panel
from . import embodiment_clone_gain_tracking_beam as structure

tracking = structure.tracking
CORNERS = (0, 1)


def paired_status(runs):
    if len(runs) != len(CORNERS) or any(r is None or r["status"] == "unassessed" for r in runs):
        return "unassessed"
    return "pass" if all(r["status"] == "pass" for r in runs) else "fail"


def study(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != tracking.SOURCE_SHA:
        raise ValueError("Prescribed panel archive hash mismatch")
    parent = json.loads(raw)
    sites = panel.stations()
    limits = parent["limits"]
    arms = {name: structure.design._changed_forearm_length(structure.design.build_arm(), delta)
            for name, delta in tracking.prior.static.source.stations.DESIGNS}
    options = []
    for option in parent["options"]:
        if (option["group"], option["anchor"]) != ("independent_panel", "prepared"):
            continue
        arm = arms[option["design"]]
        if structure.design._digest(arm.model_dump(mode="json")) != option["design_sha256"]:
            raise ValueError("Plant identity differs from source")
        cases = []
        for index in CORNERS:
            row = option["rows"][index]
            site = sites[index]
            if row["goal_m"] != site["goal_m"]:
                raise ValueError("Changed panel station")
            motion = row["motion"]
            runs = []
            if motion is not None:
                for cap in tracking.CAPS:
                    rigid = tracking.replay(arm, motion, site["goal_m"], cap)
                    beam = structure.evaluate(arm, rigid, limits["peak_root_stress_pa"],
                                              limits["peak_tip_displacement_m"])
                    runs.append(dict(rigid=rigid, beam=beam))
            cases.append(dict(index=index, **site, source_status=row["source_status"],
                              source_row_id=row["source_row_id"], request_sha256=row["request_sha256"],
                              seed_q_rad=motion["seed_q_rad"] if motion else None,
                              reference_sha256=structure.design._digest(motion) if motion else None,
                              runs=runs if motion else None))
        verdicts = [dict(cap_nm=cap, both_corners=paired_status([
            c["runs"][i]["beam"] if c["runs"] else None for c in cases]))
            for i, cap in enumerate(tracking.CAPS)]
        options.append(dict(design=option["design"], method=option["method"],
                            design_sha256=option["design_sha256"], cases=cases, verdicts=verdicts))
    return dict(schema="daedalus.panel_tracking_beam.v1", source_sha256=tracking.SOURCE_SHA,
                task_sha256=structure.design._digest([panel.TASK, sites]), corners=CORNERS,
                lineage={k: parent[k] for k in ("policy_source_sha256","adapter_sha256","checkpoint_sha256","split")},
                duration_s=parent["duration_s"], control_hz=32, plant_hz=256, payload_kg=0.,
                tracking_limit_m=limits["max_error_m"], stress_limit_pa=limits["peak_root_stress_pa"],
                tip_displacement_limit_m=limits["peak_tip_displacement_m"], options=options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quintic_report")
    print(json.dumps(study(parser.parse_args().quintic_report), sort_keys=True, indent=2, allow_nan=False))
