import json
import numpy as np

from projects.manipulator import embodiment_riser_endpoint_gravity as model


def test_pose_error_detects_rotation_and_offset_independently():
    transform=np.eye(4)
    transform[0,3]=.02
    transform[:3,:3]=model.Rotation.from_euler("x",.4).as_matrix()
    r=model.pose_error(transform,np.zeros(3),np.eye(3))
    np.testing.assert_allclose([r["position_m"],r["orientation_rad"]],[.02,.4],rtol=1e-14)


def test_archive_endpoints_use_corrected_and_true_task_poses():
    d=model.study()
    assert json.loads(json.dumps(d))==json.loads((model.peak.ref.ROOT/"embodiment-riser-endpoint-gravity-v1.json").read_bytes())
    assert d["physical_payload_kg"]==.55 and d["effective_support_nm_rad"]==1827000
    for endpoint in ("start","finish"):
        actual,command=(r for r in d["cases"] if r["endpoint"]==endpoint)
        assert actual["posture"]=="task_target_ik" and command["posture"]=="compensated_command_ik"
        assert actual["q_rad"]!=command["q_rad"]
        assert actual["fk_error_to_task"]["position_m"]<1e-12
        assert command["fk_error_to_intended"]["position_m"]<1e-12
        assert command["fk_error_to_task"]["position_m"]>2e-6
        for r in [actual,command]:
            g=r["gravity"]
            assert g["norm_m"]>d["limit_m"] and not g["passes_at_specified_support"]
            assert g["minimum_effective_nm_rad"]>d["effective_support_nm_rad"]
