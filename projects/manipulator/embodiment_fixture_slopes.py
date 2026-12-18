"""Compare prescribed Cartesian twist and centered joint differences on fixed compensated knots."""
import json
import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics, geometric_jacobian
from core.materials import get_material
from .embodiment_fixture_curvature import tip_response
from .embodiment_fixture_distributed import loads
from .embodiment_fixture_load import DEVELOPMENT_IDS, MANIFEST_SHA256, load_spec
from .embodiment_fixture_tcp import propagate
from .embodiment_fixture_wrench import ROOT, frozen, frozen_arms
from .embodiment_path import waypoints

FEEDFORWARD_SHA = "84738de084342ed9751acbfe10230ec163d4aff4b9e380c3f201c9816d472266"


def task_twist(first, last, u, duration):
    r0, r1 = [Rotation.from_matrix(t["rotation_base"]) for t in (first,last)]
    angular = (r1*r0.inv()).as_rotvec()
    linear = np.subtract(last["position_base_m"],first["position_base_m"])
    return np.r_[linear,angular]*(30*u**2*(1-u)**2/duration)


def extrema(coefficients,h):
    """Exact polynomial candidate sites including both ends of this segment."""
    result = []
    for order in range(3):
        p = np.polyder(coefficients,order)
        x = [0.,h]+[r.real for r in np.roots(np.polyder(p)) if r.imag==0. and 0.<r.real<h]
        y = np.polyval(p,x)
        result.append((float(min(y)),float(max(y))))
    return result


def replay(arm,q,slopes,times,targets,cell,spec):
    spline = CubicHermiteSpline(times,q,slopes)
    link = arm.link("forearm")
    props = link.genome.section_properties()
    modulus = get_material(link.genome.material_id).axial_modulus_pa()
    beam = (link.length_m,modulus*props.i_y_m4,modulus*props.i_x_m4)
    criteria = spec["qualification"]
    n = criteria["sampled_load_subdivisions_per_segment"]
    joints = arm.actuated_joints()
    ranges = [[] for _ in joints]
    peak = {}
    knot_errors = np.zeros(len(q))
    sites = 0
    for i,h in enumerate(np.diff(times)):
        for axis in range(len(joints)):
            ranges[axis].append(extrema(spline.c[:,i,axis],h))
        a,b,c,d = spline.c[:,i]
        for j in range(n+1):
            x = h*j/n
            p,v,acc = ((a*x+b)*x+c)*x+d,(3*a*x+2*b)*x+c,6*a*x+2*b
            fk = forward_kinematics(arm,p)
            end = fk.link_transforms["forearm"].copy()
            end[:3,3] += end[:3,0]*link.length_m
            fields = loads(arm,p,v,acc,cell["payload_kg"],spec["controller"]["known_payload_center_tool_m"])
            rot,bend = tip_response(*beam,fields)
            offset = propagate(end,fk.tool,bend,rot)["linear_tool_displacement_base_m"]
            residual = fk.tool[:3,3]-targets[i*n+j]["position_base_m"]+offset
            error = float(np.linalg.norm(residual))
            if not peak or error>peak["error_m"]:
                peak=dict(segment=i,subdivision=j,error_m=error,residual_base_m=residual.tolist())
            if j in (0,n):
                k=i+j//n
                knot_errors[k]=max(knot_errors[k],error)
            sites+=1
    rows=[]
    for joint,values in zip(joints,ranges,strict=True):
        arr=np.array(values)
        lo,hi=float(arr[:,0,0].min()),float(arr[:,0,1].max())
        speed,acc=np.abs(arr[:,1:,:]).max(axis=(0,2)).tolist()
        rows.append(dict(joint=joint.name,min_q_rad=lo,max_q_rad=hi,speed_rad_s=speed,acceleration_rad_s2=acc,
                         passes=joint.lower_limit<=lo<=hi<=joint.upper_limit and speed<=criteria["speed_limit_rad_s"]
                         and acc<=criteria["acceleration_limit_rad_s2"]))
    return dict(sites=sites,sampled_peak=peak,peak_knot_error_m=float(max(knot_errors)),
                passing_knots=int(sum(knot_errors<=criteria["ik_position_limit_m"])),joints=rows,
                kinematics_pass=all(r["passes"] for r in rows))


def study():
    feed=frozen("embodiment-fixture-feedforward-v1.json",FEEDFORWARD_SHA)
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    arms={r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    cells=[]
    for cell in feed["cases"]:
        identity={k:cell[k] for k in ("task_id","task_sha256","role","design_sha256","payload_kg")}
        if cell["task_id"] not in DEVELOPMENT_IDS:
            raise ValueError("Unexpected task")
        task=next(t for t in spec["tasks"] if t["task_id"]==cell["task_id"] and t["task_sha256"]==cell["task_sha256"])
        sha,arm=arms[cell["role"]]
        if sha!=cell["design_sha256"]:
            raise ValueError("Design mismatch")
        if cell["status"]!="evaluated":
            cells.append(dict(**identity,status="unassessed"))
            continue
        q=np.array([r["q_rad"] for r in cell["command_ik"]])
        duration=spec["reference"]["transfer_s"]
        times=np.linspace(0.,duration,len(q))
        targets=waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],
                          (len(q)-1)*spec["qualification"]["sampled_load_subdivisions_per_segment"])
        fd=np.gradient(q,times,axis=0)
        fd[[0,-1]]=0.
        original=replay(arm,q,fd,times,targets,cell,spec)
        if abs(original["sampled_peak"]["error_m"]-cell["sampled_peak"]["error_m"])>1e-15:
            raise ValueError("Archived finite-difference control differs")
        slopes=[]
        for p,t in zip(q,times,strict=True):
            twist=task_twist(targets[0],targets[-1],t/duration,duration)
            jac=geometric_jacobian(arm,p)
            rate,_,rank,_=np.linalg.lstsq(jac,twist,rcond=None)
            if rank!=6 or np.linalg.norm(jac@rate-twist)>1e-12:
                break
            slopes.append(rate)
        corrected=replay(arm,q,np.array(slopes),times,targets,cell,spec) if len(slopes)==len(q) else None
        cells.append(dict(**identity,status="evaluated" if corrected else "unresolved_twist",
                          finite_difference=original,task_jacobian=corrected))
    return dict(schema="daedalus.fixture_slopes.v1",split="development",cases=cells,
                feedforward_sha256=FEEDFORWARD_SHA,manifest_sha256=MANIFEST_SHA256,
                scope="Matched corrected knots and one-sided sample times. Undamped full rank tool Jacobian maps "
                      "the original base-frame quintic translation and SLERP angular velocity to joint rates. "
                      "Static gravity offset is applied at knots only; its derivative is omitted. Travel, speed "
                      "and acceleration extrema cover each cubic. Loaded position errors are sampled equivalent "
                      "static predictions. No torque, closed-loop tracking or vibration assessment.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
