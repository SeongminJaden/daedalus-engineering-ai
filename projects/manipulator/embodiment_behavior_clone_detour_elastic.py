"""Replay detour dwell decisions with pose-specific static tool displacement."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_detour_structure as structural

SOURCE = ("embodiment-behavior-clone-detour-structure-v1.json",
          "60030188283fba65f25964a6f0c7e06a448a5bd69e282c5853a6d11be57165be")
fb = structural.fb
windows = structural.destination.hold.combined.windows


def screen(samples, commands, error_field):
    poses = [dict(position_error_m=r[error_field], tcp_speed_m_s=r["rigid_speed_m_s"]) for r in samples]
    ends = {k: [] for k in ("kinematic", "combined")}
    for end in range(12, len(samples)):
        verdict = windows(poses[end-12:end+1], commands[end-12:end], .001)
        for k in ends:
            if verdict[k] is not None:
                ends[k].append(end)
    return ends


def study():
    beam = structural.beam
    previous = fb.dynamics.load(*SOURCE)
    data = {k: fb.dynamics.load(*spec) for k, spec in structural.SOURCES.items()}
    original = beam.split.model.source.matched.inputs()[-2]
    cases = {}
    for wall in (2, 3):
        name = f"{wall}mm"
        arm = beam.section_arm(original, (50, 70, wall))
        if fb.bc._digest(arm.model_dump(mode="json")) != previous["cases"][name]["plant_sha256"]:
            raise ValueError("Changed plant")
        cases[name] = {}
        for stage, leg, extension in (("first_hold","outbound","first_extension"),
                                      ("destination","inbound","destination_extension")):
            base = data[stage]["cases"][name]
            poses, commands = base["poses"], base["commands"]
            expected = base["first_end_ticks"]
            if wall == 3:
                ext = data[extension]["extended_3mm"]
                if ext["initial_state"] != base["final_state"]:
                    raise ValueError("Broken continuation")
                poses, commands = poses + ext["poses"], commands + ext["commands"]
                expected = ext["first_end_ticks"]
            if windows(poses,commands,.001) != expected:
                raise ValueError("Archived dwell differs")
            target = forward_kinematics(arm, data[leg]["target_q_rad"]).tool[:3,3]
            samples = []
            for tick, p in enumerate(poses):
                actual = np.asarray(p["actual_base_tool_transform"])[:3,3]
                rigid = actual-target
                if not np.isclose(np.linalg.norm(rigid),p["position_error_m"],atol=1e-14,rtol=0):
                    raise ValueError("Target mismatch")
                shift = np.asarray(beam.evaluate(arm,p["q_rad"],previous["payload_kg"])["tcp_displacement_world_m"])
                samples.append(dict(tick=tick,rigid_residual_m=rigid.tolist(),static_shift_m=shift.tolist(),
                                    rigid_error_m=p["position_error_m"], corrected_error_m=float(np.linalg.norm(rigid+shift)),
                                    rigid_speed_m_s=p["tcp_speed_m_s"]))
            rigid = screen(samples,commands,"rigid_error_m")
            corrected = screen(samples,commands,"corrected_error_m")
            cases[name][stage] = dict(rigid_windows=rigid,corrected_windows=corrected,samples=samples,
                rigid_original_deadline_status=base["status"],deadline=72,
                corrected_combined_by_deadline=any(t<=72 for t in corrected["combined"]),
                changed_position_gate_ticks=[r["tick"] for r in samples if
                    (r["rigid_error_m"]<=.0005)!=(r["corrected_error_m"]<=.0005)])
    return fb.bc.seal(dict(schema="daedalus.bc_detour_elastic.v1",source_sha256=SOURCE[1],cases=cases,
        scope="One-way gravity-only displacement in base coordinates on achieved 48 Hz hold samples, "
              "250 g payload at TCP. Original target, rigid instantaneous speeds and command residuals are fixed. "
              "No elastic velocity, vibration or flexible feedback simulation. Records end at archived release."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
