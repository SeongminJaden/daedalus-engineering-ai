"""Point payload terms and independent checks on the six unloaded entry states."""
import json
import numpy as np

from core.assembly import forward_kinematics, gravity_vector
from physics.dynamics.equations import coriolis_matrix, gravity_torques, mass_matrix
from . import embodiment_behavior_clone_entry_load as static
from .embodiment_forward import point_terms

fb, model = static.fb, static.split.model
SOURCE = "embodiment-behavior-clone-entry-load-v1.json"
SOURCE_SHA = "82f40825789cd85264591a5e69465040fc302bff6f58f86818342e709137ac74"


def terms(arm,q,v,mass):
    if not np.isfinite(mass) or mass<0:
        raise ValueError("Point mass must be finite and nonnegative")
    return point_terms(arm,q,v,mass,(0.,0.,0.))


def acceleration(arm,q,v,tau,density,*,delta,payload_kg):
    pm,pg,pv=terms(arm,q,v,payload_kg)
    mat=mass_matrix(arm,q,density)+pm
    mat[0,0]+=delta
    bias=coriolis_matrix(arm,q,v,density)@v+gravity_torques(arm,q,density)+pg+pv
    return np.linalg.solve(mat,tau-bias)


def torque(arm,q,v,a,gravity_model,*,delta,payload_kg):
    pm,pg,pv=terms(arm,q,v,payload_kg)
    return model.torque(arm,q,v,a,gravity_model,delta=delta)+pm@a+pg+pv


def verify(arm,q,v,mass,static_increment):
    pm,pg,pv=terms(arm,q,v,mass)
    pose=forward_kinematics(arm,q)
    xyz=lambda x: forward_kinematics(arm,x).tool_position()
    p=pose.tool_position()
    # Use FK differences alone for all coordinate partials and direct Cartesian
    # velocity/acceleration. Scale the time step to keep perturbations resolvable.
    h=1e-5
    jac=np.column_stack([(xyz(q+h*e)-xyz(q-h*e))/(2*h) for e in np.eye(arm.dof)])
    if np.any(v):
        dt=3e-4/max(abs(v))
        plus,minus=xyz(q+dt*v),xyz(q-dt*v)
        speed=(plus-minus)/(2*dt)
        centripetal=(plus-2*p+minus)/dt**2
    else:
        speed=centripetal=np.zeros(3)
    moments=np.array([-pose.joint_axes[j.name]@np.cross(p-pose.joint_origins[j.name],mass*gravity_vector())
                      for j in arm.actuated_joints()])
    kinetic=float(.5*v@pm@v)
    err=dict(inertia_kg_m2=float(np.max(abs(pm-mass*jac.T@jac))),
             kinetic_energy_j=abs(kinetic-.5*mass*(speed@speed)),
             gravity_moment_nm=float(max(abs(pg-moments))),
             archived_static_nm=float(max(abs(pg-static_increment))),
             velocity_bias_nm=float(max(abs(pv-mass*jac.T@centripetal))))
    if (not np.all(np.isfinite(list(err.values()))) or err["inertia_kg_m2"]>1e-9 or
        err["kinetic_energy_j"]>1e-11 or max(err[k] for k in ("gravity_moment_nm","archived_static_nm","velocity_bias_nm"))>1e-10):
        raise ValueError("Independent payload term checks failed")
    return dict(point_mass_matrix_kg_m2=pm.tolist(),gravity_holding_nm=pg.tolist(),velocity_bias_nm=pv.tolist(),
                kinetic_energy_j=kinetic,min_eigenvalue_kg_m2=float(np.linalg.eigvalsh(pm)[0]),verification_errors=err)


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    intermediate=fb.dynamics.load(static.SOURCE,src["source_sha256"])
    matched=fb.dynamics.load(static.split.SOURCE,src["matched_sha256"])
    _,_,pair,_,_,arm,key=model.source.matched.inputs()
    if key!=src["sections"]["3"]["arm_sha256"] or src["payload_com_tool_m"]!=[0.,0.,0.] or src["task_id"]!=pair["task_id"]:
        raise ValueError("Changed arm, point load, or task")
    roster={(str(r["plant_hz"]),r["schedule"]):r for r in src["rows"] if r["wall_mm"]==3}
    rows=[]
    for hz in ("192","384"):
        fixed=matched["rates_hz"][hz]
        for name,entry in (("96+40",fixed["settled_entry"]),("116+20",intermediate["rates_hz"][hz]["entry"]),("136+0",fixed["entry"])):
            q,v=map(np.asarray,(entry["q_rad"],entry["v_rad_s"]))
            old=roster[(hz,name)]
            if old["source_pose_sha256"]!=fb.bc._digest(q.tolist()):
                raise ValueError("Archived pose differs from static study")
            diff=np.subtract(old["loaded"]["signed_holding_nm"],old["unloaded"]["signed_holding_nm"])
            rows.append(dict(schedule=name,plant_hz=int(hz),state_sha256=fb.bc._digest([q.tolist(),v.tolist()]),
                             **verify(arm,q,v,src["payload_kg"],diff)))
    return fb.bc.seal(dict(schema="daedalus.bc_payload_terms.v1",source_sha256=SOURCE_SHA,plant_sha256=key,
        split="development",payload_kg=src["payload_kg"],payload_com_tool_m=[0.,0.,0.],rows=rows,
        maximum_check_errors={k:max(r["verification_errors"][k] for r in rows) for k in rows[0]["verification_errors"]},
        scope="Incremental point mass at the TCP, rigidly attached, with zero intrinsic rotational inertia. "
              "Positive holding torque opposes gravity. Velocity bias is computed at zero joint acceleration. "
              "Checks use perturbations of FK, point kinetic energy, force moments and prior static loads. "
              "These six entries were simulated unloaded. They test model consistency before loaded replay."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
