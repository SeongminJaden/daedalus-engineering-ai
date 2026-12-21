"""Evaluate gravity-only forearm response along the two achieved detour traces."""
import json

from core.assembly import gravity_vector
from . import embodiment_behavior_clone_entry_load as beam
from . import embodiment_behavior_clone_detour_destination_extension as destination

SOURCE = ("embodiment-behavior-clone-detour-destination-extension-v1.json",
          "844075cf1d851d486b63e2b6251b39106f2a5b2015a2bbaaab1cc10eec43e512")
ret = destination.preceding.leg
fb = destination.hold.fb
SOURCES = {"destination_extension": SOURCE, "destination": destination.SOURCE,
           "inbound": destination.preceding.SOURCE, "first_extension": ret.SOURCE,
           "first_hold": ret.extension.SOURCE, "outbound": ret.extension.preceding.SOURCE}
METRICS = ("peak_root_normal_stress_pa", "forearm_tip_deflection_m", "tcp_displacement_norm_m")


def study():
    data = {key: fb.dynamics.load(*spec) for key, spec in SOURCES.items()}
    mass = data["outbound"]["payload_kg"]
    if mass != data["inbound"]["payload_kg"] or mass != .25:
        raise ValueError("Changed payload between motions")
    original = beam.split.model.source.matched.inputs()[-2]
    identities = fb.dynamics.load(*destination.hold.SOURCE)
    cases = {}
    for wall in (2, 3):
        name = f"{wall}mm"
        arm = beam.section_arm(original, (50, 70, wall))
        digest = fb.bc._digest(arm.model_dump(mode="json"))
        if digest != identities["cases"][name]["plant_sha256"]:
            raise ValueError("Archived wall differs from beam")
        stages = []
        for stage in ("outbound", "first_hold", "inbound", "destination"):
            row = data[stage]["cases"][name]
            if stage in ("outbound", "inbound"):
                qs = row["motion"]["control_tick_q_rad"]
            else:
                poses = row["poses"]
                if wall == 3:
                    key = "first_extension" if stage == "first_hold" else "destination_extension"
                    extension = data[key]["extended_3mm"]
                    if extension["initial_state"] != row["final_state"] or not extension["release_eligible"]:
                        raise ValueError("Unverified extension boundary")
                    poses = poses + extension["poses"]
                qs = [p["q_rad"] for p in poses]
            if stages and stages[-1][1][-1] != qs[0]:
                raise ValueError("Discontinuous achieved path")
            stages.append((stage, qs))
        rows = []
        for stage, qs in stages:
            for tick, q in enumerate(qs):
                if tick == 0 and rows:
                    continue
                result = beam.evaluate(arm, q, mass)
                rows.append(dict(stage=stage, stage_tick=tick, elapsed_tick=len(rows),
                                 pose_sha256=fb.bc._digest(q), **result))
        elapsed = data["destination_extension"]["extended_3mm" if wall == 3 else "reused_2mm"]["elapsed_detour_s"]
        if len(rows) != round(48 * elapsed) + 1:
            raise ValueError("Incomplete detour trace")
        cases[name] = dict(plant_sha256=digest,elapsed_detour_s=elapsed,samples=len(rows),
                           forearm_mass_kg=arm.link("forearm").mass_kg(beam.RHO),
                           original_hold_timeouts=sum(data[s]["cases"][name]["status"] == "budget_exhausted" for s in ("first_hold","destination")),
                           peak_witnesses={m:max(rows,key=lambda r:r[m]) for m in METRICS},
                           pose_sequence_sha256=fb.bc._digest([r["pose_sha256"] for r in rows]))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_structure.v1",cases=cases,
        source_sha256={k:v[1] for k,v in SOURCES.items()},gravity_world_m_s2=gravity_vector().tolist(),
        payload_kg=mass,payload_com_tool_m=[0,0,0],sample_hz=48,
        scope="Each achieved control-tick configuration is evaluated as stationary. Gravity loads include the uniform "
              "forearm, distal links and TCP point mass. The clamped uniform tube model combines axial and biaxial "
              "bending stress and propagates elastic end displacement and slope to the tool. No acceleration loads, "
              "torsion, joint compliance, material allowable or intersample peak bound."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
