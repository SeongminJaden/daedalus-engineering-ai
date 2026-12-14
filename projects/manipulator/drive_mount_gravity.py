"""Incremental static holding demand from drive housings fixed to the parent links."""
import argparse
import csv
from fractions import Fraction
import json
import math
from pathlib import Path

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian, transform_point
from core.materials import get_material
from .arm import Section, build_arm, starting_sections
from .payload import _sample_poses, _section_changes, _unique_names, load_waypoints
from .startup_torque import _changed_forearm_length


_GEOMETRY = ("length_change_m","outer_height_m","outer_width_m","nominal_wall_m")


def read_bom(path):
    with Path(path).open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


def _arm_and_parts(rows,overrides=None):
    if len(rows)!=6:
        raise ValueError("Expected one BOM row for each of six joint drives")
    geometry = tuple(float(rows[0][k]) for k in _GEOMETRY)
    if not all(math.isfinite(v) for v in geometry):
        raise ValueError("BOM dimensions must be finite")
    delta,h,w,t = geometry
    sections = starting_sections()
    if overrides is not None:
        if not isinstance(overrides,dict) or "forearm" in overrides:
            raise ValueError("Optional section overrides must name non-forearm links")
        if overrides:
            updates = {}
            for key,vals in overrides.items():
                if not isinstance(vals,(list,tuple)) or len(vals)!=3:
                    raise ValueError("Each link section needs outer height, width and wall in metres")
                updates[key] = Section(*vals)
            _section_changes(sections,updates)
            sections.update(updates)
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


def _holding_assessment(arm,rows,cases,load):
    density = get_material(arm.material_id).density_kg_m3
    g = gravity_vector()
    names = [j.name for j in arm.actuated_joints()]
    fields = {"tool_mass_kg","tool_com_m","payload_kg","payload_com_m"}
    if not fields<=load.keys() or load.keys()-fields-{"section_overrides_m"}:
        raise ValueError("Supply both tool and payload masses and local centers")
    for mass,center in (("tool_mass_kg","tool_com_m"),("payload_kg","payload_com_m")):
        if type(load[mass]) not in (int,float) or not math.isfinite(load[mass]) or load[mass]<0:
            raise ValueError("Static masses must be finite and nonnegative")
        if not isinstance(load[center],(tuple,list)) or len(load[center])!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in load[center]):
            raise ValueError("Static load centers must have three finite tool-frame components")
    caps = {}
    for row in rows:
        axis = row["axis"]
        def rating(key):
            v = float(row[key])
            if not math.isfinite(v) or v<0:
                raise ValueError(f"Invalid BOM {key} for {axis}")
            return Fraction(v)
        ratio,factor = rating("ratio"),rating("blocked_output_transfer_factor")
        if ratio<=0 or not 0<factor<=1:
            raise ValueError("Invalid blocked torque transfer factor or ratio")
        scale = ratio*factor
        continuous = rating("motor_continuous_torque_nm")*scale if row.get("motor_continuous_torque_nm") not in (None,"") else None
        caps[axis] = (rating("output_torque_rating_nm"),rating("motor_torque_rating_nm")*scale,continuous,scale)
    poses,all_rows = {},[]
    for label,increment in cases.items():
        q = increment["joint_angles_rad"]
        tool = forward_kinematics(arm,q).tool
        components = dict(link_self_weight_nm=joint_torques(arm,q,density),
                          drive_housing_nm=[increment["holding_increment_nm"][j] for j in names])
        for key,mass,center in (("tool_nm","tool_mass_kg","tool_com_m"),("workpiece_nm","payload_kg","payload_com_m")):
            point = transform_point(tool,load[center])
            components[key] = -position_jacobian(arm,q,point_world=point).T@(load[mass]*g)
        joints = {}
        for i,axis in enumerate(names):
            contributions = {key:float(vector[i]) for key,vector in components.items()}
            signed = math.fsum(contributions.values())
            required = abs(Fraction(signed))
            gearbox,motor,continuous,scale = caps[axis]
            limit = min(gearbox,motor)
            criteria = [name for name,cap in (("gearbox_output",gearbox),("blocked_motor_peak",motor)) if cap==limit]
            continuous_criteria = ([k for k,v in (("gearbox_output",gearbox),("blocked_motor_continuous_proxy",continuous))
                                    if v==min(gearbox,continuous)] if continuous is not None else [])
            row = dict(joint=axis,pose=label,components_nm=contributions,signed_holding_nm=signed,
                       signed_motor_holding_nm=float(Fraction(signed)/scale),gearbox_output_rating_nm=float(gearbox),
                       blocked_motor_peak_output_nm=float(motor),gearbox_headroom_nm=float(gearbox-required),
                       motor_peak_output_headroom_nm=float(motor-required),output_headroom_nm=float(limit-required),
                       limiting_criteria=criteria,passes=required<=limit,utilization=float(required/limit) if limit else None,
                       blocked_motor_continuous_output_nm=float(continuous) if continuous is not None else None,
                       continuous_output_headroom_nm=float(min(gearbox,continuous)-required) if continuous is not None else None,
                       continuous_limiting_criteria=continuous_criteria,continuous_proxy_passes=required<=min(gearbox,continuous) if continuous is not None else None)
            joints[axis] = row
            all_rows.append(row)
        poses[label] = dict(joints=joints,passes=all(r["passes"] for r in joints.values()))
    worst = max(all_rows,key=lambda r:(r["utilization"] is None and not r["passes"],r["utilization"] or 0.))
    least = min(all_rows,key=lambda r:r["output_headroom_nm"])
    known = [r for r in all_rows if r["continuous_proxy_passes"] is not None]
    proxy = False if any(not r["continuous_proxy_passes"] for r in known) else (True if len(known)==len(all_rows) else None)
    return dict(load=load,arm_material=arm.material_id,density_kg_m3=density,poses=poses,
                all_peak_checks_pass=all(r["passes"] for r in all_rows),highest_peak_utilization=worst,
                least_peak_output_headroom=least,all_continuous_proxy_checks_pass=proxy,
                least_continuous_proxy_headroom=min(known,key=lambda r:r["continuous_output_headroom_nm"],default=None))


def drive_mount_gravity(bom_rows,masses,poses,*,static_loads=None):
    if static_loads is not None and not isinstance(static_loads,dict):
        raise ValueError("Static loads must be an object")
    arm,parts,geometry = _arm_and_parts(bom_rows,(static_loads or {}).get("section_overrides_m"))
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
    result = dict(layout=bom_rows[0]["layout"],**geometry,actual_forearm_length_m=arm.link("forearm").length_m,
                gravity_world_m_s2=gravity.tolist(),mounts=mounts,
                total_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values()),
                fixed_base_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values() if m["parent_link"] is None),
                moving_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values() if m["parent_link"] is not None),
                poses=cases,peak_by_joint=peaks)
    if static_loads is not None:
        result["static_holding"] = _holding_assessment(arm,bom_rows,cases,static_loads)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bom",type=Path)
    parser.add_argument("masses",type=Path)
    parser.add_argument("poses",type=Path)
    parser.add_argument("--static-loads",type=Path,help="Matched-pose arm, housing, tool and workpiece gravity assessment")
    args = parser.parse_args(argv)
    try:
        masses = json.loads(args.masses.read_text(encoding="utf-8"),object_pairs_hook=_unique_names)
        load = json.loads(args.static_loads.read_text(encoding="utf-8"),object_pairs_hook=_unique_names) if args.static_loads else None
        result = drive_mount_gravity(read_bom(args.bom),masses,load_waypoints(args.poses),static_loads=load)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,KeyError,TypeError,ValueError,OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
