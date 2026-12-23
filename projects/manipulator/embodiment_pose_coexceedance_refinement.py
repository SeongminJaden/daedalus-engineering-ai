"""Refine the two nominal-length 125 g co-exceedance records on a nested grid.

Even grid indices copy archived 65-point samples. Odd indices evaluate the exact
prescribed quintic, loaded inverse dynamics, and equivalent-static beam model.
Cross-payload torque parity is established only at the original indices. Counts
include both interval endpoint occurrences and give no continuous or physical guarantee.
"""
import json

import numpy as np

from . import embodiment_pose_coexceedance as coarse

wall = coarse.parent.nominal.mid.wall
SOURCE = "embodiment-pose-coexceedance-v1.json"
SHA = "56d60e276df8164826f748356d1b4f95ffd2c43c93116cac1b08122ed9fe2727"
SOURCES = {SOURCE: SHA, coarse.MID: coarse.MID_SHA, coarse.parent.SCHEDULE: coarse.parent.SCHEDULE_SHA}


def response(arm, section, q0, q1, t0, t1, interval, index):
    u = index / 128
    q, v, a = wall.base.state(q0, q1, u, t1-t0)
    torque = wall.base.inverse_dynamics(arm, q, v, a, wall.base.DENSITY)
    matrix, gravity, bias = wall.payload.point_terms(arm, q, v, .125, wall.payload.TCP)
    torque = torque + matrix @ a + gravity + bias
    beam = wall.beam.response(arm, section, (q, v, a), .125, torque, 2)
    return dict(interval=interval, grid_index=index, time_s=float((1-u)*t0+u*t1),
                shoulder_torque_nm=float(torque[1]), shoulder_speed_rad_s=float(v[1]),
                peak_stress_pa=beam["peak_stress_pa"], tip_displacement_m=beam["tip_displacement_m"])


def study():
    previous, mid, schedule = [wall.payload.load(k, v) for k, v in SOURCES.items()]
    if any(len({s[k] for s in (previous, mid, schedule)}) != 1 for k in ("demo_id", "split", "knots_sha256")):
        raise ValueError("Different route")
    route, = [r for r in schedule["cases"] if r["change_m"] == 0]
    knots = schedule["knots"]
    schedule_sha = wall.demo._digest(route["records"])
    cases = []
    for gauge in (3.5, 4):
        arm = wall.section_arm(wall.design(0., 4), (50, 70, gauge))
        ident = wall.demo._digest(arm.model_dump(mode="json"))
        section = wall.beam.section(arm)
        old, = [c for c in mid["cases"] if c["design_sha256"] == ident]
        control, = [c for c in previous["cases"] if c["design_sha256"] == ident]
        if (section != old["section"] or wall.demo._digest(old["samples"]) != control["samples_sha256"]
                or old["samples_sha256"] != control["samples_sha256"] or schedule_sha != control["joint_records_sha256"]
                or schedule_sha != old["source_joint_records_sha256"] or (control["payload_kg"], mid["payload_kg"]) != (.125, .125)):
            raise ValueError("Mismatch in joint schedule, section or midpoint trace")
        samples = []
        for i in range(len(knots)-1):
            q0, q1 = [np.asarray(r["solution"]["q_rad"]) for r in route["records"][i:i+2]]
            t0, t1 = [k["t_s"] for k in knots[i:i+2]]
            for j in range(129):
                if j % 2:
                    row = response(arm, section, q0, q1, t0, t1, i, j)
                else:
                    archived = old["samples"][65*i+j//2]
                    if (archived["interval"], archived["grid_index"]) != (i, j//2):
                        raise ValueError("Original indices differ")
                    row = dict(archived, grid_index=j)
                samples.append(row)
        fine = coarse.summarize(samples, previous["limits"])
        comparison = {}
        for key, hits in fine.items():
            original = control["exceedances"][key]
            if [[i, j//2] for i, j in hits["indices"] if j % 2 == 0] != original["indices"]:
                raise ValueError("Original exceedance indices differ")
            comparison[key] = dict(coarse_count=original["count"], fine_count=hits["count"],
                                   coarse_fraction=original["count"]/195, fine_fraction=hits["count"]/387)
        cases.append(dict(wall_mm=gauge, change_m=0., design_sha256=ident, joint_records_sha256=schedule_sha,
                          original_samples_sha256=control["samples_sha256"], samples_sha256=wall.demo._digest(samples),
                          samples=samples, comparison=comparison))
    return dict(schema="daedalus.pose_coexceedance_refinement.v1", scope=__doc__, sources=SOURCES,
                split=mid["split"], demo_id=mid["demo_id"], knots_sha256=mid["knots_sha256"],
                initial_seed_rad=schedule["initial_seed_rad"], payload_kg=.125, tcp_local_center_m=wall.payload.TCP,
                limits=previous["limits"], cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
