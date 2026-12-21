"""Third nominal calibration pose screening with a constant load per wall model."""
from itertools import product
import json

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_load_pair as pair

PARENT = ("embodiment-behavior-clone-load-pair-v1.json",
          "15fdaa3439d7b4130a4386a060b385f9b8a7ed3c6e8634f01ab9e6b2eef16dd5")


def study():
    load = pair.envelope.fb.dynamics.load
    prior = load(*PARENT)
    poses = load(*pair.SOURCES["poses"])["poses"]
    fixed = prior["reference_ticks"]
    if [poses[str(i)]["q_rad"] for i in fixed] != prior["q_rad"]:
        raise ValueError("Archived calibration poses changed")
    cases = screen(prior, poses, [[*fixed, tick] for tick in sorted(map(int, poses)) if tick not in fixed])
    best = max(cases,key=lambda c:c["certified_gap_lower_nm"])
    return pair.envelope.fb.bc.seal(dict(schema="daedalus.bc_load_triples.v1", parent_sha256=PARENT[1],
        pose_source_sha256=pair.SOURCES["poses"][1], channels=prior["channels"], mass_limits_kg=prior["mass_limits_kg"],
        center_half_width_m=prior["center_half_width_m"], overlap_threshold_nm=2*prior["per_reading_error_nm"], cases=cases,
        best_tick=best["ticks"][-1], best_margin_nm=best["margin_nm"],
        scope="Nominal archived static poses, calibrated offsets, independent bounded reading errors. "
              "Each model has one mass and one center across all six readings. Torque rows follow "
              "the listed pose order and then channel order. Tick order labels comparisons only. "
              "Acquisition motion, settling, measurement time and hardware were not evaluated."))


def screen(prior, poses, triplets):
    masses = prior["mass_limits_kg"]
    radius = prior["center_half_width_m"]
    threshold = 2 * prior["per_reading_error_nm"]
    access = pair.envelope.access
    original = access.loaded.model.source.matched.inputs()[-2]
    arms = [access.tare.beam.section_arm(original, (50, 70, wall)) for wall in (2, 3)]
    names = prior["channels"]
    indices = [next(i for i,j in enumerate(original.actuated_joints()) if j.name == name) for name in names]
    gravity = gravity_vector()
    def geometry(q):
        fk = forward_kinematics(original, q)
        def sensitivity(center):
            point = fk.tool_position() + fk.tool[:3,:3] @ center
            return -(position_jacobian(original, q, point_world=point).T @ gravity)[indices]
        base = sensitivity(np.zeros(3))
        coeff = np.column_stack([base] + [sensitivity(v)-base for v in np.eye(3)])
        tares = [joint_torques(a,q,access.loaded.model.source.DENSITY)[indices] for a in arms]
        def direct(wall_index, mass, center):
            p = fk.tool_position() + fk.tool[:3,:3] @ center
            return tares[wall_index] - [fk.joint_axes[n] @ np.cross(p-fk.joint_origins[n], mass*gravity)
                                        for n in names]
        return tares[0]-tares[1], coeff, direct
    geometries = {int(t): geometry(v["q_rad"]) for t,v in poses.items()}
    cases = []
    for triplet in triplets:
        selected = [geometries[t] for t in triplet]
        params, gap = pair.minimize_gap(np.concatenate([v[0] for v in selected]),
            np.vstack([v[1] for v in selected]), masses, radius)
        def direct(wall, mass, center):
            return np.concatenate([v[2](wall,mass,center) for v in selected])
        witnesses = []
        for wall,p in enumerate(params):
            mass, center = float(p[0]), p[1:]/p[0]
            if not masses[0]-1e-12 <= mass <= masses[1]+1e-12 or max(abs(center)) > radius+1e-12:
                raise ValueError("Unphysical load")
            witnesses.append(dict(wall_mm=wall+2,mass_kg=mass,center_tool_m=center.tolist(),
                                  torque_nm=direct(wall,mass,center).tolist()))
        upper = float(max(abs(np.subtract(witnesses[0]["torque_nm"], witnesses[1]["torque_nm"]))))
        # At fixed center the projection is linear in mass; at fixed mass it is affine
        # in center. Its extrema occur among the two masses and eight cube vertices.
        weights = np.array(gap["projection_weights"])
        weights /= max(1., sum(abs(weights)))
        extrema = [[float(weights @ direct(w,m,np.array(c))) for m in masses
                    for c in product((-radius,radius),repeat=3)] for w in (0,1)]
        lower = max(0., min(extrema[0])-max(extrema[1])-1e-12)
        if abs(lower-upper)>1e-9 or abs(upper-gap["upper_nm"])>1e-9:
            raise ValueError("Independent vertex bound and physical witness disagree")
        cases.append(dict(ticks=triplet, certified_gap_lower_nm=lower,
            direct_witness_gap_nm=upper, margin_nm=lower-threshold, witnesses=witnesses,
            projection_weights=weights.tolist(),
            decision="separated" if lower>threshold else "ambiguous" if upper<=threshold else "unresolved"))
    return cases


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
