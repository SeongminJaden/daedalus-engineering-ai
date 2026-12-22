"""Rigid detour plant with a replacement composite forearm in the existing link frame."""
from itertools import product
import json
import numpy as np
from core.assembly import forward_kinematics, geometric_jacobian, gravity_vector
from physics.dynamics.equations import coriolis_matrix, gravity_torques, mass_matrix
from physics.dynamics.inertia import link_inertia
from .embodiment_forward import point_terms
from . import embodiment_behavior_clone_detour_composite as source

SOURCE = ("embodiment-behavior-clone-detour-composite-v1.json",
          "15fa38e02c37ce52c6c70d97650b939a96f6c2df1c6eb7b2af3fa2836243870e")
prior = source.trace.prior


def body_terms(arm,q,v,mass,center,inertia):
    """Forearm M, holding torque and inertial velocity bias; Jacobian follows forearm ancestors only."""
    def geometry(qs):
        frame = forward_kinematics(arm,qs).link_transforms["forearm"]
        rotation = frame[:3,:3]
        jac = geometric_jacobian(arm,qs,frame[:3,3]+rotation@center,link_name="forearm")
        return jac,rotation
    jac,rot = geometry(q)
    jv,jw = jac[:3],jac[3:]
    iw = rot@inertia@rot.T
    omega = jw@v
    speed = np.linalg.norm(v)
    jdot_v = np.zeros(6)
    if speed:
        h = 1e-5/speed
        jdot_v = ((geometry(q+h*v)[0]-geometry(q-h*v)[0])/(2*h))@v
    return (mass*jv.T@jv + jw.T@iw@jw, -mass*jv.T@gravity_vector(),
            mass*jv.T@jdot_v[:3] + jw.T@(iw@jdot_v[3:] + np.cross(omega,iw@omega)))


def plant_terms(arm,q,v,case,payload_kg,*,density=2700.):
    """M,G,Cv of the aligned arm plus TCP payload with the stock forearm replaced once."""
    q,v = np.asarray(q),np.asarray(v)
    link = arm.link("forearm")
    stock = body_terms(arm,q,v,link.mass_kg(density),link.com_local(),link_inertia(link,density))
    body = body_terms(arm,q,v,case["mass_kg"],case["center_of_mass_m"],case["inertia_com_kg_m2"])
    pm,pg,pc = point_terms(arm,q,v,payload_kg,(0.,0.,0.))
    M = mass_matrix(arm,q,density) + pm + body[0] - stock[0]
    M[0,0] += prior.grid.beam.replay.access.loaded.model.yaw_delta(arm.link("base_column"),density)
    return M,gravity_torques(arm,q,density)+pg+body[1]-stock[1],coriolis_matrix(arm,q,v,density)@v+pc+body[2]-stock[2]


def component_check(arm,q,v,case):
    # Cuboid second-order quadrature realizes each solid by point masses for rigid energy exactly.
    nodes = np.array(list(product((-1.,1.),repeat=3)))/(2*np.sqrt(3))
    parts = case["components"]
    local = np.vstack([p["center_m"]+nodes*p["dimensions_m"] for p in parts])
    weights = np.repeat([p["mass_kg"]/8 for p in parts],8)
    def xyz(qs):
        T = forward_kinematics(arm,qs).link_transforms["forearm"]
        return local@T[:3,:3].T+T[:3,3]
    h = 1e-5
    deriv = [(xyz(q+h*e)-xyz(q-h*e))/(2*h) for e in np.eye(arm.dof)]
    holding = np.array([-np.sum(weights*(d@gravity_vector())) for d in deriv])
    vel = np.tensordot(v,deriv,axes=1)
    energy = .5*np.sum(weights*np.sum(vel**2,axis=1))
    M,G,_ = body_terms(arm,q,v,case["mass_kg"],case["center_of_mass_m"],case["inertia_com_kg_m2"])
    return float(np.max(np.abs(holding-G))),float(abs(energy-.5*v@M@v))


def study():
    src = prior.fb.dynamics.load(*SOURCE)
    states = prior.fb.dynamics.load(*prior.grid.SOURCE)
    base = prior.grid.beam.replay.access.loaded.model.source.matched.inputs()[-2]
    rows=[]
    for candidate in src["candidates"]:
        arm = prior.grid.beam.replay.structural.beam.section_arm(base,candidate["dimensions_mm"])
        if prior.fb.bc._digest(arm.model_dump(mode="json"))!=candidate["section_design_sha256"]:
            raise ValueError("Section geometry changed")
        for wall_case,case in candidate["cases"].items():
            samples=[]
            for history,payload_rows in states["cases"].items():
                for key,record in payload_rows.items():
                    for metric,w in record["peak_witnesses"].items():
                        q,v,a = [np.array(w["sample"][k]) for k in ("q_rad","v_rad_s","a_rad_s2")]
                        M,G,C = plant_terms(arm,q,v,case,record["plant_payload_kg"])
                        ge,ke = component_check(arm,q,v,case)
                        eigen = np.linalg.eigvalsh(M)
                        tau = M@a+G+C
                        roundtrip=float(np.max(abs(np.linalg.solve(M,tau-G-C)-a)))
                        if (ge>1e-8 or ke>1e-11 or eigen[0]<=0 or roundtrip>1e-8 or
                                not np.isfinite([ge,ke,roundtrip,*eigen]).all()):
                            raise ValueError("Rigid dynamics cross-check failed")
                        samples.append(dict(history=history,payload_g=int(key),metric=metric,substep=w["substep"],
                            trace_sha256=record["trace_sha256"],plant_gravity_nm=G.tolist(),
                            plant_kinetic_energy_j=.5*v@M@v,min_matrix_eigenvalue_kg_m2=eigen[0],
                            gravity_check_error_nm=ge,energy_check_error_j=ke,round_trip_error_rad_s2=roundtrip))
            rows.append(dict(section=candidate["dimensions_mm"],wall_case=wall_case,
                             rigid_properties_sha256=prior.fb.bc._digest(case),samples=samples))
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_composite_plant.v1", source_sha256=SOURCE[1],
        loads_sha256=prior.grid.SOURCE[1],rows=rows,scope="Stock forearm removed and composite mass, off-axis "
        "center and full COM tensor inserted once into aligned rigid arm; TCP point payload retained. "
        "Eight original archived motion states per assembly, no new trajectory. Independent component point "
        "quadrature and finite differences of FK verify replacement-body gravity and kinetic energy, "
        "not physical hardware location, strength, contact, numerical trajectory convergence or tracking."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
