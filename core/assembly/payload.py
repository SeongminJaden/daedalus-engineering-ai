"""Intersect static output-torque constraints over a set of robot poses."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import math

import numpy as np

from .frames import transform_point
from .kinematics import forward_kinematics, position_jacobian
from .model import Assembly, JointType
from .statics import gravity_vector, joint_torques


@dataclass(frozen=True)
class PayloadEnvelope:
    feasible: bool
    min_payload_kg: float | None
    max_payload_kg: float | None
    limiting_joint: str | None
    limiting_pose: str | None

    def accepts(self, payload_kg: float) -> bool:
        """Check a nonnegative tip mass against the sampled static constraints."""
        if not math.isfinite(payload_kg) or payload_kg < 0:
            raise ValueError("Expected a finite nonnegative mass in kg")
        return (self.min_payload_kg is not None and payload_kg >= self.min_payload_kg
                and (self.max_payload_kg is None or payload_kg <= self.max_payload_kg))


def static_payload_envelope(
    assembly: Assembly,
    poses: Mapping[str, Sequence[float]],
    limits_nm: Mapping[str, float],
    density_kg_m3: float,
    *,
    margin: float = 1.0,
    tool_mass_kg: float = 0.0,
    tool_com_m: Sequence[float] = (0.0, 0.0, 0.0),
) -> PayloadEnvelope:
    """Bound additional payload at the tool origin under symmetric torque limits.

    The fixed tool centre of mass is an XYZ offset in the local tool frame.
    Angles follow actuated joint order in radians. The multiplier applies to
    total holding torque, including link and tool weight. A feasible result with no
    upper bound means these poses impose no finite static torque ceiling.
    """
    joints = assembly.actuated_joints()
    if not joints or any(j.type != JointType.REVOLUTE for j in joints):
        raise ValueError("Expected revolute actuators with torque limits in N m")
    if not poses or set(limits_nm) != {j.name for j in joints}:
        raise ValueError("Provide poses and exactly one limit per actuated joint")
    if not math.isfinite(margin) or margin < 1:
        raise ValueError("Torque margin must be finite and at least one")
    if not math.isfinite(density_kg_m3) or density_kg_m3 <= 0:
        raise ValueError("Expected a finite positive link density")
    if any(not math.isfinite(v) or v <= 0 for v in limits_nm.values()):
        raise ValueError("Expected finite positive joint output limits")

    if not math.isfinite(tool_mass_kg) or tool_mass_kg < 0:
        raise ValueError("Expected a finite nonnegative tool mass in kg")
    tool_com = np.asarray(tool_com_m, dtype=float)
    if tool_com.shape != (3,) or not np.isfinite(tool_com).all():
        raise ValueError("Expected three finite tool centre of mass coordinates in metres")

    gravity = gravity_vector()
    lower, upper = 0.0, math.inf
    limiting_joint = limiting_pose = None
    for name, q in poses.items():
        angles = np.asarray(q, dtype=float)
        if (angles.shape != (len(joints),) or not np.isfinite(angles).all()
                or not assembly.within_limits(angles)):
            raise ValueError(f"Invalid joint configuration for pose {name!r}")
        bias = joint_torques(assembly, angles, density_kg_m3)
        if tool_mass_kg:
            tool = forward_kinematics(assembly, angles).tool
            centre = transform_point(tool, tool_com)
            jacobian = position_jacobian(assembly, angles, point_world=centre)
            bias -= jacobian.T @ (tool_mass_kg * gravity)
        slope = -position_jacobian(assembly, angles).T @ gravity
        if not np.isfinite(bias).all() or not np.isfinite(slope).all():
            raise ValueError(f"Nonfinite torque at pose {name!r}")
        for joint, offset, rate in zip(joints, bias, slope):
            limit = limits_nm[joint.name] / margin
            # A vertical lever can leave a roundoff-sized gravity moment.
            if abs(rate) < 1e-12:
                if abs(offset) > limit:
                    lower = math.inf
                continue
            # A folded link can oppose the payload. Keep both signed bounds.
            lo, hi = sorted(((-limit - offset) / rate, (limit - offset) / rate))
            lower = max(lower, float(lo))
            if hi < upper:
                upper = float(hi)
                limiting_joint, limiting_pose = joint.name, name

    if not math.isfinite(lower) or lower > upper:
        return PayloadEnvelope(False, None, None, None, None)
    return PayloadEnvelope(True, lower, upper if math.isfinite(upper) else None,
                           limiting_joint, limiting_pose)
