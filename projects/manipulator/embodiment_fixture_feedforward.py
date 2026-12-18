"""One offline gravity precompensation of development position commands."""
import json

import numpy as np

from core.assembly import forward_kinematics
from core.materials import get_material
from .embodiment_fixture_curvature import TCP_SHA, tip_response
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_load import DEVELOPMENT_IDS, IK_SHA256, MANIFEST_SHA256, load_paths, load_spec, segment_samples
from .embodiment_fixture_tcp import propagate
from .embodiment_fixture_wrench import ROOT, frozen, frozen_arms
from .embodiment_path import screen, solve_path, waypoints

PROJECTION_SHA = "3e891cba2d90726df5f99ebf1f9bff144db4205bb1062d208a9f54ba6a78fd1f"


def commands(targets, gravity):
    result = []
    for target, knot in zip(targets,gravity,strict=True):
        if target["index"] != knot["index"] or not knot["solved"]:
            raise ValueError("Missing matched nominal gravity knot")
        position = np.subtract(target["position_base_m"],knot["linear_tool_displacement_base_m"])
        result.append(dict(target,position_base_m=position.tolist()))
    return result


def study():
    previous = frozen("embodiment-fixture-projection-v1.json",PROJECTION_SHA)
    gravity = frozen("embodiment-fixture-tcp-v1.json",TCP_SHA)
    spec = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    paths = load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    arms = {r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    settings = spec["qualification"]
    limit = settings["ik_position_limit_m"]
    duration = spec["reference"]["transfer_s"]
    subdivisions = settings["sampled_load_subdivisions_per_segment"]
    cells = []
    for old in previous["cases"]:
        identity = {k:old[k] for k in ("task_id","task_sha256","role","design_sha256","payload_kg")}
        if old["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected task")
        task = next(t for t in spec["tasks"] if t["task_id"]==old["task_id"] and t["split"]=="development")
        path = next(t for t in paths["tasks"] if t["task_sha256"]==task["task_sha256"]==old["task_sha256"])
        ref = next(c for c in gravity["cases"] if all(c[k]==v for k,v in identity.items()))
        sha,arm = arms[old["role"]]
        if sha != old["design_sha256"]:
            raise ValueError("Design mismatch")
        if old["status"]!="evaluated":
            cells.append(dict(**identity,status="unassessed"))
            continue
        records = solve_path(arm,commands(path["reference"],ref["knots"]))
        kinematics = screen(arm,records,duration,settings["speed_limit_rad_s"],settings["acceleration_limit_rad_s2"])
        cell = dict(**identity,kinematics=kinematics,command_ik=records)
        cells.append(cell)
        if kinematics["status"]!="pass":
            cell["status"]="unassessed"
            continue
        q = np.array([r["q_rad"] for r in records])
        targets = waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],
                            (len(q)-1)*subdivisions)
        link = arm.link("forearm")
        props = link.genome.section_properties()
        modulus = get_material(link.genome.material_id).axial_modulus_pa()
        beam = (link.length_m,modulus*props.i_y_m4,modulus*props.i_x_m4)
        knots = {}
        peak = {}
        for i,j,p,v,a in segment_samples(q,np.linspace(0.,duration,len(q)),subdivisions):
            fk = forward_kinematics(arm,p)
            end = fk.link_transforms["forearm"].copy()
            end[:3,3] += end[:3,0]*link.length_m
            fields = loads(arm,p,v,a,old["payload_kg"],spec["controller"]["known_payload_center_tool_m"])
            rotation,bend = tip_response(*beam,fields)
            offset = propagate(end,fk.tool,bend,rotation)["linear_tool_displacement_base_m"]
            residual = (fk.tool[:3,3]-targets[i*subdivisions+j]["position_base_m"])+offset
            error = float(np.linalg.norm(residual))
            site = dict(segment=i,subdivision=j,loaded_residual_base_m=residual.tolist(),error_m=error)
            if not peak or error>peak["error_m"]:
                peak = site
            if j in (0,subdivisions):
                index = i+j//subdivisions
                before = next(s for s in old["knots"][index]["sides"] if (s["segment"],s["subdivision"])==(i,j))
                knots.setdefault(index,[]).append(dict(**site,previous_error_m=before["loaded_m"],passes=error<=limit))
        cell.update(status="evaluated",sites=old["sites"],knots=[dict(index=k,sides=s) for k,s in knots.items()],
                    passing_knots=sum(all(s["passes"] for s in sides) for sides in knots.values()),
                    previous_passing_knots=sum(k["all_loaded_sides_pass"] for k in old["knots"]),
                    sampled_peak=peak,previous_sampled_peak_m=old["peaks"]["loaded_position_error_m"]["value"])
    return dict(schema="daedalus.fixture_feedforward.v1",split="development",cases=cells,position_limit_m=limit,
                projection_sha256=PROJECTION_SHA,static_tcp_sha256=TCP_SHA,ik_sha256=IK_SHA256,manifest_sha256=MANIFEST_SHA256,
                scope="Offline known load in each cell. Subtract nominal static gravity displacement once from each "
                      "position command, retain prescribed orientation, solve rigid IK and interpolate. Recompute "
                      "equivalent static bending from corrected q, velocity and acceleration; score original targets. "
                      "Knot position only, continuous kinematic extrema. No validation of closed-loop tracking, "
                      "output torque, elastic vibration, or loaded orientation.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
