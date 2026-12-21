"""Fixed encoder offsets across the three achieved poses under each wall hypothesis."""
import json
import math
import numpy as np
from scipy.optimize import linprog
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_behavior_clone_encoder_box as independent

SOURCE=("embodiment-behavior-clone-encoder-box-v1.json",
        "5ca31598b788c59bd0a4b6aba3c752e630d32de5a6e917e8c8e8bcb257461b10")
SEARCH_DEG=1.
MAX_STEPS=5


def search(arms,density,channels,row,threshold,*,pose_dependent=False,bound_deg=None,proposal_fraction=.95):
    reported=np.array(row["q_rad"])
    joints=arms[0].actuated_joints()
    shape=reported.shape if pose_dependent else (len(joints),)
    n=math.prod(shape)
    indices=[next(i for i,j in enumerate(joints) if j.name==name) for name in channels]
    limit=SEARCH_DEG if bound_deg is None else bound_deg
    if not math.isfinite(limit) or limit<0:
        raise ValueError("Expected a finite nonnegative search bound")
    if not 0<proposal_fraction<=1:
        raise ValueError("Expected a proposal fraction in (0,1]")
    max_bias=math.radians(limit)
    low=np.maximum(-max_bias,np.array([j.lower_limit for j in joints])-reported)
    high=np.minimum(max_bias,np.array([j.upper_limit for j in joints])-reported)
    low=low.ravel() if pose_dependent else low.max(axis=0)
    high=high.ravel() if pose_dependent else high.min(axis=0)
    models=[dict(wall_mm=m["wall_mm"],mass_kg=float(np.clip(m["mass_kg"],.2,.3)),
                 center_tool_m=np.clip(m["center_tool_m"],-.1,.1).tolist()) for m in row["witnesses"]]
    def predict(w,bias):
        a,m=arms[w],models[w]
        readings=[]
        for q in reported+bias.reshape(shape):
            fk=forward_kinematics(a,q)
            pos=fk.tool_position()+fk.tool[:3,:3]@m["center_tool_m"]
            readings.extend(joint_torques(a,q,density)[indices]-[
                fk.joint_axes[name]@np.cross(pos-fk.joint_origins[name],m["mass_kg"]*gravity_vector())
                for name in channels])
        return np.array(readings)
    b=np.zeros(2*n)
    attempts=[]
    for iteration in range(MAX_STEPS+1):
        torques=np.array([predict(w,v) for w,v in enumerate(b.reshape(2,n))])
        delta=torques[0]-torques[1]
        gap=float(np.max(abs(delta)))
        attempts.append(dict(iteration=iteration,max_difference_nm=gap,
                             max_bias_deg=float(np.rad2deg(np.max(abs(b))))))
        if gap<=threshold:
            for w,v in enumerate(b.reshape(2,n)):
                models[w].update(true_minus_reported_rad=v.reshape(shape).tolist(),torque_nm=torques[w].tolist())
            return dict(status="overlap",iterations=attempts,models=models,reported_angles_rad=reported.tolist(),
                        minimum_tested_witness_radius_deg=math.ceil(np.rad2deg(np.max(abs(b)))*1e6)/1e6,
                        common_corrected_nm=torques.mean(axis=0).tolist(),max_required_noise_nm=gap/2)
        if iteration==MAX_STEPS:
            break
        columns=[]
        for w,v in enumerate(b.reshape(2,n)):
            for unit in np.eye(n):
                step=1e-5*unit
                columns.append((1-2*w)*(predict(w,v+step)-predict(w,v-step))/2e-5)
        jac=np.column_stack(columns)
        # Load variables are absolute [mass, tool-frame first moment] per wall.
        # The forward moment is affine in them at fixed angles.
        coeff=[]
        current=[]
        for w,v in enumerate(b.reshape(2,n)):
            model=models[w]
            saved=model.copy()
            current.extend([model["mass_kg"], *(model["mass_kg"]*np.array(model["center_tool_m"]))])
            model.update(mass_kg=0.,center_tool_m=[0.,0.,0.])
            tare=predict(w,v)
            model["mass_kg"]=1.
            central=predict(w,v)
            coeff.append((1-2*w)*(central-tare))
            for axis in np.eye(3):
                model["center_tool_m"]=axis.tolist()
                coeff.append((1-2*w)*(predict(w,v)-central))
            model.update(saved)
        loads=np.column_stack(coeff)
        residual=delta-jac@b-loads@current
        rows=np.column_stack((jac,loads,np.zeros(len(delta))))
        mag=np.zeros((4*n,2*n+9))
        mag[:,:2*n]=np.vstack((np.eye(2*n),-np.eye(2*n)))
        mag[:,-1]=-1
        physical=[]
        for w in range(2):
            for j in range(3):
                for sign in (-1,1):
                    r=np.zeros(2*n+9)
                    r[2*n+4*w]=-.1
                    r[2*n+4*w+1+j]=sign
                    physical.append(r)
        sol=linprog([0]*(2*n+8)+[1],A_ub=np.vstack((rows,-rows,mag,physical)),
                    b_ub=np.r_[proposal_fraction*threshold-residual,proposal_fraction*threshold+residual,np.zeros(4*n+12)],
                    bounds=list(zip(low,high))*2+([(.2,.3)]+[(None,None)]*3)*2+[(0,max_bias)])
        if not sol.success:
            break
        b=np.clip(sol.x[:2*n],np.tile(low,2),np.tile(high,2))
        for m,x in zip(models,sol.x[2*n:-1].reshape(2,4)):
            m.update(mass_kg=float(np.clip(x[0],.2,.3)),center_tool_m=np.clip(x[1:]/x[0],-.1,.1).tolist())
    return dict(status="unresolved",iterations=attempts,reason="No nonlinear witness within bounded local search")


def study():
    fb=independent.shared.uncertainty.angles.PAIR.envelope.fb
    src=fb.dynamics.load(*SOURCE)
    exact=fb.dynamics.load(*independent.shared.uncertainty.SOURCE)
    if src["exact_release_sha256"]!=independent.shared.uncertainty.SOURCE[1]:
        raise ValueError("Different archived release triples")
    access=independent.shared.uncertainty.angles.PAIR.envelope.access
    original=access.loaded.model.source.matched.inputs()[-2]
    arms=[access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    cases={}
    for name,row in exact["actual"].items():
        old=src["cases"][name]
        res=search(arms,access.loaded.model.source.DENSITY,exact["channels"],row,2*src["reading_error_nm"])
        cases[name]=dict(exact_margin_nm=row["margin_nm"],inherited_sufficient_radius_deg=old["certified_radius_deg"],
            independent_witness_radius_deg=old["overlap"]["witness_radius_deg"],fixed_bias_search=res)
    return fb.bc.seal(dict(schema="daedalus.bc_encoder_bias.v1",source_sha256=SOURCE[1],
        exact_source_sha256=src["exact_release_sha256"],search_bound_deg=SEARCH_DEG,max_linear_proposals=MAX_STEPS,
        reading_error_nm=src["reading_error_nm"],cases=cases,scope="Each hypothetical wall uses one fixed six-joint "
        "true-minus-reported bias vector across all three stops within joint travel. Initialize at the exact-angle closest "
        "mass and center, then fit one admissible load per wall across all poses. Each nonlinear overlap is an existence witness. "
        "The prior all-directions sufficient bound applies by inclusion; the fixed-bias ambiguity threshold is unknown."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
