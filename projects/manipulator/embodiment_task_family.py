"""Generate a geometry-independent Cartesian task preregistration, without robotics dependencies."""
import hashlib
import json


# Authored fixture datums in base-frame millimeters. Each split has its own fixture and motion template.
FIXTURES = (
    ("panel_rows","development",(370,160,-70),(-24,12,18),(32,32,35),
     (4,-8,6),(12,3,-5),((0,0,0),(0,20,-15))),
    ("staggered_slots","reserved",(395,205,50),(18,20,-16),(-18,-12,12),
     (-5,7,-9),(8,-4,14),((0,0,0),(-15,10,20))),
)


def digest(value):
    data = json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def pose(origin, offset, shift, angles):
    return dict(position_m=[(o+d+s)/1000 for o,d,s in zip(origin,offset,shift)],
                extrinsic_xyz_deg=list(angles))


def generate():
    tasks = []
    for fixture,split,origin,start,end,start_angles,end_angles,shifts in FIXTURES:
        for number,shift in enumerate(shifts,1):
            row = dict(task_id=f"{fixture}-{number:02d}",lineage=fixture+"-v1",split=split,
                       fixture_origin_mm=list(origin),station_offset_mm=list(shift),
                       start=pose(origin,start,shift,start_angles),finish=pose(origin,end,shift,end_angles))
            row["task_sha256"] = digest(row)
            tasks.append(row)
    spec = dict(schema="daedalus.independent_cartesian_tasks.v1",family="fixture_datum_transfer_v1",
                provenance=dict(source="Authored synthetic fixture locations, offsets and rotations on metric drawing grids.",
                                generator="projects.manipulator.embodiment_task_family.generate",
                                construction="Explicit fixture origin + station offset + endpoint offset along base axes. "
                                             "No arm models, earlier tool endpoints, sampled arm configurations or IK outputs enter target generation.",
                                permitted_use="Synthetic simulation and evaluation",execution="specification_only"),
                frame=dict(reference="right-handed robot base frame",controlled_point="tool frame origin",
                           rotation="Active tool-to-base rotation. Extrinsic rotations about fixed base X then Y then Z in degrees."),
                reference=dict(transfer_s=2.,hold_s=2.,ik_intervals=12,position="Straight line between prescribed endpoints.",
                               progress="s(u)=10u^3-15u^4+6u^5, u=t/2",orientation="Shortest quaternion SLERP using s(u), hold final tool frame.",
                               joint_interpolation="Piecewise cubic Hermite, centered interior knot velocities, zero endpoint joint velocities."),
                split_rule="Panel rows are development tasks. Staggered slots are reserved. Keep whole fixture lineages together. "
                           "Reserved tasks remain unscored until design, policy and thresholds are locked. A failed target stays assigned.",
                designs=dict(candidate="986df4fc219479683d608ea8c00b538948a5daf06a90ff2f83a6e4c633291a5e",
                             baseline="d5a90e5189d456d7e64154b36f882157723ce2cc2e9d4a029ac625fdb7b3d1dd"),
                controller=dict(hz=96,plant_rk4_hz=192,predictor_rk4_hz=96,observation_delay_updates=1,
                                nominal_payload_kg=.5,known_payload_center_tool_m=[.04,.02,0.],gain_kp=36.,gain_kd=12.,
                                estimation_intervals=48,position_step_rad="2*pi/4096",velocity_step_rad_s=.01,
                                estimator_position_phase=0.,estimator_velocity_phase_levels=[0.,.5],
                                mass_update="At hold onset fit observed data only. Retain fit failures as unassessed.",
                                inputs=["declared reference and nominal model","delayed joint positions and velocities",
                                        "past clipped applied output torques"]),
                evaluator_only=dict(physical_payload_kg=.55,other_hidden_inputs=["current true plant state","true mass","IK or score of the other arm"]),
                qualification=dict(ik_seed_q_rad=[0.,-.25,.5,0.,-.25,0.],ik_max_nfev_per_knot=160,
                                   ik_warm_start="Use the last successful knot and retain each failed knot.",
                                   ik_position_limit_m=1e-7,ik_orientation_limit_rad=1e-7,
                                   travel="Use each frozen design's joint limits",speed_limit_rad_s=2.,
                                   acceleration_limit_rad_s2=8.,output_limits_nm=[10.]*6,
                                   sampled_load_subdivisions_per_segment=8,include_both_knot_accelerations=True),
                scoring=dict(rate_hz=48,transfer_metrics=["position RMS","orientation RMS","signed terminal pose error"],
                             hold_position_limit_m=.0005,hold_speed_limit_m_s=.001,hold_dwell_s=.25,
                             rule="Use actual tool origin versus prescribed final Cartesian position. Both inclusive thresholds "
                                  "must hold for 13 consecutive samples (12 intervals). Score hold from 2 through 4 s including endpoints.",
                             verdict="Record IK, kinematic, sampled load, travel, clipping, estimator, completion and dwell status separately. "
                                     "Overall success requires all checks, completion without clipping, and an observed dwell.",
                             failure_accounting="Never discard a failed or unassessed task. Report per design, split and phase over all assigned tasks.",
                             pairing="Use identical task ID, task digest and phase to pair designs."),
                tasks=tasks)
    spec["spec_sha256"] = digest(spec)
    return spec


if __name__=="__main__":
    print(json.dumps(generate(),indent=2,sort_keys=True,allow_nan=False))
