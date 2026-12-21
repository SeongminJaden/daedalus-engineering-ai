"""Single simultaneous static shoulder/elbow reading with known point payload."""
from itertools import product
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques, forward_kinematics
from . import embodiment_behavior_clone_release_selection as previous
from . import embodiment_behavior_clone_midwall_integral as integral

fb,access=previous.fb,previous.access
SOURCE="embodiment-behavior-clone-release-selection-v1.json"
SOURCE_SHA="9c0a2e440d8cf35e678f9e63224885c36805cfb6b05b033e53632605b533eaac"


def choose(raw, predictions, offset, error):
    if not np.isfinite(error) or error<0:
        raise ValueError("Expected a finite nonnegative channel bound")
    if offset is None:
        return dict(status="unknown_offsets",candidates=sorted(predictions),selected_wall_mm=None)
    y=np.asarray(raw)-offset
    if y.shape!=(2,) or not np.isfinite(y).all():
        raise ValueError("Expected finite simultaneous shoulder and elbow readings")
    rounding=8*np.finfo(float).eps*max(1.,max(abs(y)))
    possible=[w for w,p in predictions.items() if np.max(abs(y-p))<=error+rounding]
    return dict(status="selected" if len(possible)==1 else "ambiguous" if possible else "inconsistent",
                candidates=possible,selected_wall_mm=possible[0] if len(possible)==1 else None)


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    mid=fb.dynamics.load(integral.SOURCE,integral.SOURCE_SHA)
    leg=fb.dynamics.load(integral.mid.SOURCE,mid["source_sha256"])
    plan=fb.dynamics.load(integral.mid.leg.SOURCE,leg["source_sha256"])
    direct=fb.dynamics.load(integral.mid.leg.previous.thin.SOURCE,plan["source_sha256"])
    sensor=fb.dynamics.load(*previous.ambiguity.preflight.tare.calibration.SOURCES["sensors"])
    names=src["channels"]
    offset=np.array([sensor["synthetic_offsets_nm"][n] for n in names])
    err=src["per_reading_bound_nm"]
    q=np.array(plan["poses"]["0"]["q_rad"])
    original=access.loaded.model.source.matched.inputs()[-2]
    axes=[next(i for i,j in enumerate(original.actuated_joints()) if j.name==n) for n in names]
    predicted={}
    for w in (2,3,2.5):
        a=access.tare.beam.section_arm(original,(50,70,w))
        torques=joint_torques(a,q,access.loaded.model.source.DENSITY,tip_force_n=.25*gravity_vector())
        zero=np.zeros(a.dof)
        delta=access.loaded.model.yaw_delta(a.link("base_column"),access.loaded.model.source.DENSITY)
        independent=access.loaded.payload.torque(a,q,zero,zero,None,delta=delta,payload_kg=.25)
        if not np.allclose(torques,independent,atol=1e-12,rtol=0):
            raise ValueError("Inconsistent static gravity equations")
        predicted[w]=torques
    centers={w:predicted[w][axes] for w in (2,3)}
    diff=centers[3]-centers[2]
    threshold=float(np.max(abs(diff))/2)
    midpoint=(centers[2]+centers[3])/2+offset
    rows={}
    for w in (2,3):
        case=src["cases"][f"{w}mm"]
        start=mid["cases"][f"{w}mm"]["motion"]["trace"][0]
        raw=np.array(case["synthetic_center_readings_nm"][0])
        if (q.tolist()!=case["actual_pose_pair_q_rad"][0] or not np.allclose(q,direct["start_q_rad"],atol=0,rtol=0)
            or start["speed_m_s"]!=0 or start["position_norm_m"]!=0 or not np.array_equal(raw,centers[w]+offset)):
            raise ValueError("Start pose, rest state or raw observation changed")
        selected=choose(raw,centers,offset,err)
        choice=selected["selected_wall_mm"]
        rows[str(w)]=dict(raw_synthetic_nm=raw.tolist(),decision=selected,
            corners=[choose(raw+err*np.array(signs),centers,offset,err) for signs in product((-1,1),repeat=2)],
            unknown_offset_control=choose(raw,centers,None,err),start_gravity_correction_nm=(
                (predicted[choice]-predicted[2.5]).tolist() if choice is not None else None))
    return fb.bc.seal(dict(schema="daedalus.bc_single_reading.v1",source_sha256=SOURCE_SHA,midpoint_sha256=integral.SOURCE_SHA,
        geometry_sha256=direct["geometry_sha256"],q_rad=q.tolist(),v_rad_s=np.zeros(original.dof).tolist(),
        tool_transform_base=forward_kinematics(original,q).tool.tolist(),channels=names,payload_kg=.25,error_nm=err,
        calibrated_offsets_nm=offset.tolist(),holding_torque_nm_by_wall={str(w):v.tolist() for w,v in predicted.items()},
        model_difference_channels_nm=diff.tolist(),first_ambiguous_total_channel_bound_nm=threshold,
        largest_gap_channel=names[int(np.argmax(abs(diff)))],cases=rows,
        common_midpoint_controls=dict(at_threshold=choose(midpoint,centers,offset,threshold),
            at_registered_bound=choose(midpoint,centers,offset,err)),scope="Synthetic stationary point load at "
            "the common initial pose. Unique selection requires known channel offsets or a total error bound "
            "including residual bias. Unknown independent offsets force abstention. Equal inclusive boxes "
            "of radius e first touch at half the largest channel separation. Correction is selected model "
            "gravity minus 2.5 mm model gravity at this pose only; recompute at later configurations. "
            "No dynamic compensation, sensor accuracy, physical settling or shorter route verified."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
