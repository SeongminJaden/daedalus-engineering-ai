"""Intersect static output-torque constraints over a set of robot poses."""
from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
import math

import numpy as np

from .frames import transform_point
from .kinematics import forward_kinematics, position_jacobian
from .model import Assembly, JointType
from .statics import gravity_vector, joint_torques


def _rated_interval(names, bias, slopes, ratings, unit, *, nonnegative=False, exact=False):
    """Intersect the affine output torque limits on one scalar parameter."""
    lower, upper = {}, {}
    constant_overloads = []
    for name, base, slope, cap in zip(names, bias, slopes, ratings, strict=True):
        base, slope, cap = map(Fraction, (base, slope, cap))
        if slope:
            lower[name], upper[name] = sorted(((-cap-base)/slope, (cap-base)/slope))
        elif abs(base) > cap:
            constant_overloads.append(name)
    lo, hi = max(lower.values(), default=None), min(upper.values(), default=None)
    if nonnegative:
        lo = max(0, lo) if lo is not None else 0
    feasible = not constant_overloads and (hi is None or lo <= hi)
    low_key, high_key = "minimum_"+unit, "maximum_"+unit
    result = dict(feasible=feasible, constant_overloads=constant_overloads,
                  lower_limiting_joints=[name for name,v in lower.items() if v == lo],
                  upper_limiting_joints=[name for name,v in upper.items() if v == hi])
    result[low_key] = result[high_key] = None
    if exact:
        if feasible:
            result[low_key], result[high_key] = lo, hi
        return result
    if feasible and lo is not None:
        a = float(lo)
        result[low_key] = math.nextafter(a, math.inf) if a < lo else a
    if feasible and hi is not None:
        b = float(hi)
        result[high_key] = math.nextafter(b, -math.inf) if b > hi else b
        if result[low_key] > result[high_key]:
            result.update(feasible=False, reason="no representable value inside interval")
            result[low_key] = result[high_key] = None
    return result


@dataclass(frozen=True)
class JointTorqueRequirement:
    joint: str
    limiting_pose: str
    required_nm: float
    spare_nm: float
    signed_holding_nm: float | None = None


@dataclass(frozen=True)
class PayloadEnvelope:
    feasible: bool
    min_payload_kg: float | None
    max_payload_kg: float | None
    limiting_joint: str | None
    limiting_pose: str | None
    target_kg: float | None = None
    joint_requirements: tuple[JointTorqueRequirement, ...] = ()
    min_limiting_joint: str | None = None
    min_limiting_pose: str | None = None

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
    target_kg: float | None = None,
    margin: float = 1.0,
    tool_mass_kg: float = 0.0,
    tool_com_m: Sequence[float] = (0.0, 0.0, 0.0),
    payload_com_m: Sequence[float] = (0.0, 0.0, 0.0),
) -> PayloadEnvelope:
    """Bound additional payload at a specified tool-local center under symmetric torque limits.

    The fixed tool centre of mass is an XYZ offset in the local tool frame.
    Angles follow actuated joint order in radians. The multiplier applies to
    total holding torque, including link and tool weight. A feasible result with no
    upper bound means these poses impose no finite static torque ceiling.
    Supply target_kg to report each joint's peak absolute torque including
    margin, even when the requested payload violates a limit.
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

    if target_kg is not None and (not math.isfinite(target_kg) or target_kg < 0):
        raise ValueError("Expected a finite nonnegative target mass in kg")
    if not math.isfinite(tool_mass_kg) or tool_mass_kg < 0:
        raise ValueError("Expected a finite nonnegative tool mass in kg")
    tool_com = np.asarray(tool_com_m, dtype=float)
    if tool_com.shape != (3,) or not np.isfinite(tool_com).all():
        raise ValueError("Expected three finite tool centre of mass coordinates in metres")

    payload_com = np.asarray(payload_com_m, dtype=float)
    if payload_com.shape != (3,) or not np.isfinite(payload_com).all():
        raise ValueError("Expected three finite payload centre of mass coordinates in metres")
    peaks: dict[str, JointTorqueRequirement] = {}
    gravity = gravity_vector()
    lower, upper = 0.0, math.inf
    limiting_joint = limiting_pose = None
    min_joint = min_pose = None
    for name, q in poses.items():
        angles = np.asarray(q, dtype=float)
        if (angles.shape != (len(joints),) or not np.isfinite(angles).all()
                or not assembly.within_limits(angles)):
            raise ValueError(f"Invalid joint configuration for pose {name!r}")
        bias = joint_torques(assembly, angles, density_kg_m3)
        tool = forward_kinematics(assembly, angles).tool
        if tool_mass_kg:
            centre = transform_point(tool, tool_com)
            jacobian = position_jacobian(assembly, angles, point_world=centre)
            bias -= jacobian.T @ (tool_mass_kg * gravity)
        payload_center = transform_point(tool, payload_com)
        slope = -position_jacobian(assembly, angles, point_world=payload_center).T @ gravity
        if not np.isfinite(bias).all() or not np.isfinite(slope).all():
            raise ValueError(f"Nonfinite torque at pose {name!r}")
        for joint, offset, rate in zip(joints, bias, slope):
            rating = limits_nm[joint.name]
            limit = rating / margin
            # A vertical lever can leave a roundoff-sized gravity moment.
            if abs(rate) < 1e-12:
                rate = 0.0
            if target_kg is not None:
                signed_holding = float(offset) + float(rate) * target_kg
                required = margin * abs(signed_holding)
                if not math.isfinite(required):
                    raise ValueError(f"Nonfinite target torque at pose {name!r}")
                previous = peaks.get(joint.name)
                if previous is None or required > previous.required_nm:
                    peaks[joint.name] = JointTorqueRequirement(
                        joint.name, name, required, rating - required, signed_holding)
            if rate == 0.0:
                if abs(offset) > limit:
                    lower = math.inf
                continue
            # A folded link can oppose the payload. Keep both signed bounds.
            lo, hi = sorted(((-limit - offset) / rate, (limit - offset) / rate))
            if lo > lower:
                lower = float(lo)
                min_joint, min_pose = joint.name, name
            if hi < upper:
                upper = float(hi)
                limiting_joint, limiting_pose = joint.name, name

    if not math.isfinite(lower) or lower > upper:
        return PayloadEnvelope(False, None, None, None, None, target_kg, tuple(peaks.values()))
    return PayloadEnvelope(True, lower, upper if math.isfinite(upper) else None,
                           limiting_joint, limiting_pose, target_kg, tuple(peaks.values()), min_joint, min_pose)
