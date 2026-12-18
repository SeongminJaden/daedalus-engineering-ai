"""Position residuals and transverse bending in the prescribed target frame."""
import json
import numpy as np

from core.assembly import forward_kinematics
from core.materials import get_material
from .embodiment_fixture_curvature import tip_response
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_load import DEVELOPMENT_IDS, IK_SHA256, MANIFEST_SHA256, load_paths, load_spec, segment_samples, waypoints
from .embodiment_fixture_tcp import propagate
from .embodiment_fixture_wrench import ROOT, frozen, frozen_arms

MOTION_SHA = "e89421354ecd179d90292be1fee88eeae3e470e63e07f7bf51e372abd995f1fd"


def project(rotation, nominal, displacement):
    """Return signed target-local coordinates in metres for all three base-frame vectors."""
    result = {}
    for key, vector in (("nominal",nominal),("displacement",displacement),("loaded",nominal+displacement)):
        local = rotation.T @ vector
        result[key] = dict(local_xyz_m=local.tolist(),normal_m=float(local[2]),
                           tangential_m=float(np.linalg.norm(local[:2])),norm_m=float(np.linalg.norm(local)))
    return result


def study():
    archive = frozen("embodiment-fixture-tool-motion-v1.json",MOTION_SHA)
    manifest = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    paths = load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    arms = {r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    divisions = manifest["qualification"]["sampled_load_subdivisions_per_segment"]
    limit = manifest["qualification"]["ik_position_limit_m"]
    duration = manifest["reference"]["transfer_s"]
    cells = []
    for cell in archive["cases"]:
        identity = {k:cell[k] for k in ("task_id","task_sha256","role","design_sha256","payload_kg")}
        if identity["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected task")
        task = next(t for t in manifest["tasks"] if t["task_id"]==cell["task_id"] and t["split"]=="development")
        path = next(t for t in paths["tasks"] if t["task_sha256"]==cell["task_sha256"]==task["task_sha256"])
        design = next(d for d in path["designs"] if d["role"]==cell["role"])
        sha,arm = arms[cell["role"]]
        if not sha==cell["design_sha256"]==design["design_sha256"]:
            raise ValueError("Design mismatch")
        if cell["status"]!="verified":
            cells.append(dict(**identity,status="unassessed"))
            continue
        q = np.array([p["q_rad"] for p in design["waypoints"]])
        targets = waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],
                            (len(q)-1)*divisions)
        section = arm.link("forearm")
        props = section.genome.section_properties()
        modulus = get_material(section.genome.material_id).axial_modulus_pa()
        beam = (section.length_m, modulus*props.i_y_m4, modulus*props.i_x_m4)
        peaks = {}
        knots = {}
        count = 0
        for i,j,p,v,a in segment_samples(q,np.linspace(0.,duration,len(q)),divisions):
            t = targets[i*divisions+j]
            fk = forward_kinematics(arm,p)
            end = fk.link_transforms["forearm"].copy()
            end[:3,3] += end[:3,0]*section.length_m
            fields = loads(arm,p,v,a,cell["payload_kg"],manifest["controller"]["known_payload_center_tool_m"])
            rotation,bend = tip_response(*beam,fields)
            loaded = propagate(end,fk.tool,bend,rotation)
            delta = np.array(loaded["linear_tool_displacement_base_m"])
            witness = cell["peaks"]["motion_m"]
            if (i,j)==(witness["segment"],witness["subdivision"]) and not np.allclose(
                    delta,witness["motion"]["linear_tool_displacement_base_m"],atol=1e-16,rtol=0):
                raise ValueError("Frozen tool displacement mismatch")
            nominal = fk.tool[:3,3]-t["position_base_m"]
            components = project(np.asarray(t["rotation_base"]),nominal,delta)
            row = dict(segment=i,subdivision=j,time_s=duration*t["time_fraction"],**components)
            for key,value in (("absolute_normal_displacement_m",abs(components["displacement"]["normal_m"])),
                              ("tangential_displacement_m",components["displacement"]["tangential_m"]),
                              ("loaded_position_error_m",components["loaded"]["norm_m"])):
                if key not in peaks or value>peaks[key]["value"]:
                    peaks[key]=dict(value=value,**row)
            if j in (0,divisions):
                index = i+j//divisions
                control = design["waypoints"][index]
                if abs(control["position_error_m"]-components["nominal"]["norm_m"])>1e-14:
                    raise ValueError("Frozen IK position residual mismatch")
                knot = knots.setdefault(index,dict(index=index,nominal_pass=control["position_error_m"]<=limit,
                                                   all_loaded_sides_pass=True,sides=[]))
                passed = components["loaded"]["norm_m"]<=limit
                knot["all_loaded_sides_pass"] &= passed
                knot["sides"].append(dict(segment=i,subdivision=j,loaded_m=components["loaded"]["norm_m"],passes=passed))
            count += 1
        if count!=cell["sites"]:
            raise ValueError("Missing motion sites")
        cells.append(dict(**identity,status="evaluated",sites=count,peaks=peaks,knots=list(knots.values()),
                          changed_knots=sum(k["nominal_pass"]!=k["all_loaded_sides_pass"] for k in knots.values())))
    return dict(schema="daedalus.fixture_projection.v1",split="development",motion_sha256=MOTION_SHA,
                ik_sha256=IK_SHA256,manifest_sha256=MANIFEST_SHA256,ik_position_limit_m=limit,cases=cells,
                convention="Prescribed target local +Z as normal, local XY as tangent plane; a convention since "
                           "the manifest supplies no physical panel surface normal. Residual = actual minus target.",
                scope="Knot-only comparison of original IK position threshold with linearized loaded tool errors. "
                      "Both one-sided accelerations must pass at internal knots. Intermediate samples show path "
                      "interpolation and bending. Closed-loop dwell and reserved scores remain separate.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
