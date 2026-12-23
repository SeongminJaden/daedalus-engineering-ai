"""Three-pose calibration selection using fit-pool orientations alone."""
from itertools import combinations
import json
import numpy as np
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from . import embodiment_tcp_pivot_readout as readout

pivot = readout.pivot
READOUT = ("embodiment-tcp-pivot-readout-v1.json","6d807591d73cb77716f98e2a362cc8783d5ee932ca99c34f5fb79925e2773873")
FIT_DEG = ((0,0,0),(15,0,0),(0,15,0),(-15,0,0),(0,-15,0),(0,0,15),(0,0,-15))
TIE_EPS = 1e-12


def select(pool):
    """Score all triples. Missing IK poses invalidate every triple containing them."""
    scores = []
    for ids in combinations(range(len(pool)),3):
        entry = dict(ids=list(ids),status="unavailable_ik",smallest_singular_value=None,condition_number=None)
        scores.append(entry)
        if any(pool[i] is None for i in ids):
            continue
        a = np.vstack([np.column_stack((np.asarray(pool[i])[:3,:3],-np.eye(3))) for i in ids])
        singular = np.linalg.svd(a,compute_uv=False)
        entry.update(smallest_singular_value=float(singular[-1]),
                     status="full_rank" if np.linalg.matrix_rank(a)==6 else "unobservable")
        if entry["status"] == "full_rank":
            entry["condition_number"] = float(singular[0]/singular[-1])
    valid = [s for s in scores if s["status"]=="full_rank"]
    best = max((s["smallest_singular_value"] for s in valid),default=None)
    tied = [s["ids"] for s in valid if best-s["smallest_singular_value"] <= TIE_EPS]
    return dict(triples=scores,tied_ids=tied,selected_ids=tied[0] if tied else None)


def experiment(pool, verification, tip, center):
    selection = select(pool)
    values = {}
    for name,ids in (("baseline",[0,1,2]),("selected",selection["selected_ids"])):
        if ids is None or any(pool[i] is None for i in ids):
            values[name] = None
            continue
        fitting = [pool[i] for i in ids]
        clean = pivot.fit(pivot.input_record(fitting))
        trials = []
        if verification is not None:
            frames = np.array([*fitting,verification])
            for seed in readout.SEEDS:
                observed = readout.perturb(frames,seed,*readout.SCENARIOS["combined"])
                trials.append(dict(seed=seed,**readout.evaluate(observed[:3],observed[3],frames[3],tip,center)))
        values[name] = dict(ids=ids,clean_fit=clean,trials=trials)
    return dict(selection=selection,evaluations=values)


def study():
    prior = pivot.pose_solver.route.design.prior
    src = prior.load(*readout.SOURCE)
    noise = prior.load(*READOUT)
    route = prior.load(*pivot.POSES)
    if noise["sources"][readout.SOURCE[0]] != readout.SOURCE[1] or src["sources"][pivot.POSES[0]] != pivot.POSES[1]:
        raise ValueError("Calibration sources disagree")
    arm = prior.clone.bc.build_arm()
    actual = arm.model_copy(deep=True)
    actual.tool_offset_m += src["synthetic_tip_offset_m"][0]
    digest = prior.clone.bc._digest
    seed = src["records"][0]["ik"]["seed_q_rad"]
    if (digest(arm.model_dump(mode="json")) != src["design_sha256"] or digest(seed)!=src["seed_sha256"]
            or digest(actual.model_dump(mode="json")) != src["extended_design_sha256"]):
        raise ValueError("Seed or model mismatch")
    start = forward_kinematics(actual,seed).tool
    pool = []
    for vector in FIT_DEG:
        rotation = start[:3,:3] @ Rotation.from_rotvec(np.deg2rad(vector)).as_matrix()
        ik = pivot.pose_solver.solve_seeded(actual,start[:3,3],rotation,seed)
        accepted = (ik["within_limits"] and ik["position_error_m"] <= route["position_tolerance_m"]
                    and ik["orientation_error_rad"] <= route["orientation_tolerance_rad"])
        frame = forward_kinematics(arm,ik["q_rad"]).tool.tolist() if accepted else None
        pool.append(dict(rotation_vector_local_deg=vector,ik=ik,accepted=accepted,base_from_flange=frame))
    if any(r["base_from_flange"] != s["base_from_flange"] for r,s in zip(pool[:3],src["records"][:3],strict=True)):
        raise ValueError("Original fit-pose controls differ")
    held = src["records"][-1]
    if held["role"] != "verification" or tuple(held["rotation_vector_local_deg"]) in FIT_DEG:
        raise ValueError("Verification orientation leaked into fit pool")
    result = experiment([p["base_from_flange"] for p in pool],held["base_from_flange"],
                        src["synthetic_tip_offset_m"],src["synthetic_pivot_base_m"])
    old, = (c for c in noise["cases"] if c["name"] == "combined")
    if result["evaluations"]["baseline"]["trials"] != old["trials"]:
        raise ValueError("Original noisy calibration did not reproduce")
    return dict(schema="daedalus.tcp_pivot_pose_design.v1",sources=dict([readout.SOURCE,READOUT,pivot.POSES]),
                extended_design_sha256=src["extended_design_sha256"],seed_sha256=src["seed_sha256"],
                fit_candidates=pool,fit_pool_sha256=digest(pool),verification_pose_sha256=digest(held),
                verification_rotation_vector_local_deg=held["rotation_vector_local_deg"],result=result,
                protocol="Three accepted orientations maximizing smallest singular value; ties within 1e-12 use "
                         "lexicographically first index triple. Common seed, fixed pivot, 7 fit candidates, 1 reserved "
                         "orientation. Eight paired combined-noise trials use identical draws by slot in each set.",
                scope="One synthetic nominal arm, one previously used verification orientation. Finite-grid "
                      "conditioning comparison only; no motion between poses, acquisition-cost or hardware validation.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
