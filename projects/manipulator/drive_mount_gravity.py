"""Incremental static holding demand from drive housings fixed to the parent links."""
import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, position_jacobian, transform_point
from .arm import Section, build_arm, starting_sections
from .payload import _sample_poses, _section_changes, _unique_names, load_waypoints
from .startup_torque import _changed_forearm_length


_GEOMETRY = ("length_change_m","outer_height_m","outer_width_m","nominal_wall_m")


def read_bom(path):
    with Path(path).open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


def _arm_and_parts(rows):
    if len(rows)!=6:
        raise ValueError("Expected one BOM row for each of six joint drives")
    geometry = tuple(float(rows[0][k]) for k in _GEOMETRY)
    if not all(math.isfinite(v) for v in geometry):
        raise ValueError("BOM dimensions must be finite")
    delta,h,w,t = geometry
    sections = starting_sections()
    forearm = Section(h,w,t)
    _section_changes(sections,{"forearm":forearm})
    arm = build_arm(sections|{"forearm":forearm})
    if arm.link("forearm").length_m+delta<=0:
        raise ValueError("Forearm length after the BOM change must be positive")
    arm = _changed_forearm_length(arm,delta)
    parts = {}
    for row in rows:
        axis = row["axis"]
        if (axis in parts or not row["drive"] or float(row["quantity"])!=1 or
                tuple(float(row[k]) for k in _GEOMETRY)!=geometry or
                row["layout"]!=rows[0]["layout"]):
            raise ValueError("BOM requires unique axes, quantity one and a common layout and geometry")
        parts[axis] = row["drive"]
    if set(parts)!={j.name for j in arm.actuated_joints()}:
        raise ValueError("BOM axes do not match the six-axis manipulator")
    return arm,parts,dict(zip(_GEOMETRY,geometry))


def _drive_identity(name):
    # BOM spreadsheet cells are escaped by the stock CSV exporter.
    if name.lstrip().startswith(("=","+","-","@","＝","＋","－","＠")) or name.startswith(("\t","\r","\n")):
        return "'"+name
    return name


def drive_mount_gravity(bom_rows,masses,poses):
    arm,parts,geometry = _arm_and_parts(bom_rows)
    joints = arm.actuated_joints()
    names = [j.name for j in joints]
    if not isinstance(masses,dict) or set(masses)!={"axes"} or not isinstance(masses["axes"],dict) or set(masses["axes"])!=set(names):
        raise ValueError("Provide mass records for all six BOM axes")
    mounts = {}
    for j in joints:
        record = masses["axes"][j.name]
        if not isinstance(record,dict) or not {"mass_kg","drive"}<=record.keys() or record.keys()-{"mass_kg","drive","offset_parent_m"}:
            raise ValueError("Each mass record needs drive and mass_kg, with optional offset_parent_m")
        name = record["drive"]
        if not isinstance(name,str) or _drive_identity(name)!=parts[j.name]:
            raise ValueError(f"Drive name does not match BOM axis {j.name}")
        mass = record["mass_kg"]
        offset = record.get("offset_parent_m",[0.,0.,0.])
        if type(mass) not in (int,float) or not math.isfinite(mass) or mass<0:
            raise ValueError("Each drive mass must be finite and nonnegative")
        if not isinstance(offset,(list,tuple)) or len(offset)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in offset):
            raise ValueError("Expected three finite parent-frame offset components in metres")
        mounts[j.name] = dict(drive=name,parent_link=j.parent,mass_kg=mass,offset_parent_m=list(offset))
    checked = _sample_poses(arm,poses,0)
    gravity = gravity_vector()
    cases = {}
    for label,q in checked.items():
        fk = forward_kinematics(arm,q)
        total = np.zeros(len(joints))
        contributions = {}
        for j in joints:
            mount = mounts[j.name]
            local = j.origin_transform()[:3,3]+np.asarray(mount["offset_parent_m"])
            if j.parent is None:
                world,torque = local,np.zeros(len(joints))
            else:
                world = transform_point(fk.link_transforms[j.parent],local)
                jac = position_jacobian(arm,q,point_world=world,link_name=j.parent)
                torque = -jac.T@(mount["mass_kg"]*gravity)
            total += torque
            contributions[j.name] = dict(com_world_m=world.tolist(),holding_increment_nm=dict(zip(names,torque.tolist())))
        cases[label] = dict(joint_angles_rad=q,holding_increment_nm=dict(zip(names,total.tolist())),drives=contributions)
    peaks = {}
    for name in names:
        label = max(cases,key=lambda p:abs(cases[p]["holding_increment_nm"][name]))
        value = cases[label]["holding_increment_nm"][name]
        peaks[name] = dict(pose=label,signed_holding_increment_nm=value,absolute_holding_increment_nm=abs(value))
    return dict(layout=bom_rows[0]["layout"],**geometry,actual_forearm_length_m=arm.link("forearm").length_m,
                gravity_world_m_s2=gravity.tolist(),mounts=mounts,
                total_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values()),
                fixed_base_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values() if m["parent_link"] is None),
                moving_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values() if m["parent_link"] is not None),
                poses=cases,peak_by_joint=peaks)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bom",type=Path)
    parser.add_argument("masses",type=Path)
    parser.add_argument("poses",type=Path)
    args = parser.parse_args(argv)
    try:
        masses = json.loads(args.masses.read_text(encoding="utf-8"),object_pairs_hook=_unique_names)
        result = drive_mount_gravity(read_bom(args.bom),masses,load_waypoints(args.poses))
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,KeyError,TypeError,ValueError,OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
