"""Shared joint-angle perturbations on both achieved release-pose triples."""
import json

from . import embodiment_behavior_clone_pose_uncertainty as angles

SOURCE=("embodiment-behavior-clone-release-envelope-v1.json",
        "1d459e07b8ed4a61f1680a5e2d376fe87a3c41175a655d4ee28a8ddd2fd6962d")


def study():
    fb=angles.PAIR.envelope.fb
    parent=fb.dynamics.load(*SOURCE)
    threshold=2*parent["per_channel_error_nm"]
    config=dict(channels=parent["channels"],mass_limits_kg=parent["mass_limits_kg"],
                center_half_width_m=parent["per_axis_center_radius_m"],overlap_threshold_nm=threshold)
    cases={}
    for wall in ("2mm","3mm"):
        clean=parent["actual"][wall]
        if clean["decision"]!="separated" or clean["ticks"]!=[0,36,72]:
            raise ValueError("Changed achieved-pose control")
        poses={str(t):{"q_rad":q} for t,q in zip(clean["ticks"],clean["q_rad"],strict=True)}
        run=angles.perturb(config,clean,poses,SOURCE[1])
        # The helper also supports commanded-pose archives. Here the pose source
        # for every row is the recorded release envelope pinned above.
        witness={key:run[key] for key in ("ticks","trials","ambiguity_witness_bound_deg","nominal_q_rad",
            "actual_q_rad","perturbation_deg","joint_limits_rad","models","common_offset_corrected_readings_nm")}
        witness["max_required_noise_nm"]=max(abs(x) for m in witness["models"] for x in m["required_error_nm"])
        cases[wall]=dict(exact_control=dict(status=clean["decision"],lower_nm=clean["certified_gap_lower_nm"],
                         upper_nm=clean["direct_witness_gap_nm"],margin_nm=clean["margin_nm"]),witness=witness)
    return fb.bc.seal(dict(schema="daedalus.bc_release_uncertainty.v1",source_sha256=SOURCE[1],**config,cases=cases,
        scope="Each achieved triple supplies its own three reported joint poses including start. Both candidate "
              "walls share a single perturbed true pose per reading. Joint-angle errors can vary by axis and "
              "pose within a common bound and obey travel limits. One mass and one tool-frame center per candidate "
              "across six readings. Calibrated synthetic static torques. Directional witnesses give upper bounds "
              "on the error needed for ambiguity; smaller tested radii do not establish robust separation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
