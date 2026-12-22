"""Translational manipulability principal axes at registered bench IK poses."""
import json

import numpy as np
from core.assembly import position_jacobian
from . import embodiment_heldout_directional_motion as prior

SOURCE = ("embodiment-heldout-directional-motion-v1.json",
          "2eeab87d9704f7523a00849514759e6f099cddbfc0ab78d80bb10dccad663fbe")


def ellipsoid(J, chord=None):
    U, s, _ = np.linalg.svd(J, full_matrices=False)
    tol = 1e-12*s[0]
    rank = int(np.sum(s > tol))
    # A repeated minimum defines a subspace. Do not report an arbitrary axis.
    axis = U[:,-1].copy() if s[-2]-s[-1] > tol else None
    if axis is not None and axis[np.argmax(np.abs(axis))] < 0:
        axis *= -1
    result = dict(singular_values_m_per_rad=s.tolist(),rank=rank,
                  condition_number=float(s[0]/s[-1]) if rank==3 else None,
                  weakest_axis_base=axis.tolist() if axis is not None else None,
                  worst_direction_rad_per_m=float(1/s[-1]) if rank==3 else None)
    if chord:
        u = np.array(chord["direction_base"])
        demand = float(np.linalg.norm((U.T@u)/s)) if rank==3 else None
        if demand is not None and not np.isclose(demand,chord["norm_rad_per_m"],rtol=1e-11,atol=0):
            raise ValueError("Ellipsoid differs from frozen directional solve")
        result.update(chord_rad_per_m=demand, unsigned_chord_axis_cosine=abs(float(axis@u)) if axis is not None else None)
    return result


def study():
    src = prior.source
    bc = src.retarget.bc
    archive = src.retarget.frozen.load(*SOURCE)
    ik = src.retarget.frozen.load(*src.SOURCE)
    if archive["retarget_sha256"] != src.SOURCE[1]:
        raise ValueError("Unexpected pose source")
    cases = {c["design_sha256"]:c for c in ik["cases"]}
    rows = []
    for r in archive["records"]:
        c = cases[r["design_sha256"]]
        arm = bc._changed_forearm_length(bc.build_arm(), c["forearm_change_m"])
        p = c["policies"][r["policy"]]["samples"][r["sample"]]
        q = p["ik"]["retarget_q_rad"]
        if (bc._digest(arm.model_dump(mode="json")) != r["design_sha256"] or
                bc._digest(p) != r["parent_row_sha256"] or bc._digest(q) != r["pose_sha256"]):
            raise ValueError("Changed design or pose identity")
        rows.append({k:v for k,v in r.items() if k not in ("solution","status")} |
                    dict(accepted=p["passes"], ellipsoid=ellipsoid(position_jacobian(arm,q),r["solution"])
                         if p["passes"] else None))
    return dict(schema="daedalus.heldout_manipulability.v1", directional_sha256=SOURCE[1],
                retarget_sha256=src.SOURCE[1], split=ik["split"],trajectory_group_id=ik["trajectory_group_id"],
                records=rows,scope="Position Jacobian on a unit Euclidean joint-rate ball, tool orientation free. "
                "Singular axes in base XYZ, opposite signs equivalent. Numerical rank cutoff 1e-12 times maximum "
                "singular value. No operational near-singularity cutoff, independent joint-rate caps or path guarantee.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
