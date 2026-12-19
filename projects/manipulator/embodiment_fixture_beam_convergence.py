"""Free-vibration sensitivities using energy-integrated two-node bending elements."""
import json
import math

import numpy as np
from scipy.linalg import eigh
from core.materials import get_material
from .embodiment_fixture_wrench import frozen, frozen_arms

SOURCE = "d814dcaa465a8ecccc28841193bb55d7a0edcc27d9c13b78b6601091fa416da1"


def frequency(n, length, ei, line_mass, tip, *, shear=None, rotary=0., root_stiffness_nm_rad=None):
    """Exact static interpolation, consistent kinetic energy, clamped root."""
    h = length/n
    w0, theta0, w1, theta1 = np.eye(4)
    flexibility = 0. if shear is None else 1/shear
    # Rotation is quadratic under constant element shear force. Integrate transverse
    # slope = rotation + shear strain to match the independent end displacements.
    c = (w1-w0-h*(theta0+theta1)/2)/(-h/6-2*ei*flexibility/h)
    b = theta1-theta0-c
    shear_force = -2*ei*c/h**2
    ke, me = np.zeros((4,4)), np.zeros((4,4))
    nodes, weights = np.polynomial.legendre.leggauss(4)
    for node, weight in zip(nodes,weights):
        u = (node+1)/2
        theta = theta0+b*u+c*u**2
        w = w0+h*(theta0*u+b*u**2/2+c*u**3/3+shear_force*flexibility*u)
        curvature = (b+2*c*u)/h
        ke += h*weight/2*(ei*np.outer(curvature,curvature)+flexibility*np.outer(shear_force,shear_force))
        me += h*weight/2*(line_mass*np.outer(w,w)+rotary*np.outer(theta,theta))
    k, m = (np.zeros((2*n+2,2*n+2)) for _ in range(2))
    for j in range(n):
        sl = slice(2*j,2*j+4)
        k[sl,sl] += ke
        m[sl,sl] += me
    m[-2,-2] += tip
    free = 2  # Clamp both root DOFs unless a rotational spring is specified.
    if root_stiffness_nm_rad is not None:
        if not math.isfinite(root_stiffness_nm_rad) or root_stiffness_nm_rad < 0:
            raise ValueError("Expected finite nonnegative rotational stiffness")
        if root_stiffness_nm_rad == 0:
            return 0.  # Unrestrained rigid rotation about the pinned root.
        k[1,1] += root_stiffness_nm_rad
        free = 1
    first = eigh(k[free:,free:],m[free:,free:],eigvals_only=True,subset_by_index=(0,0))[0]
    return math.sqrt(first)/(2*math.pi)


def study():
    src = frozen("embodiment-fixture-bending-modes-v1.json",SOURCE)
    design, arm = next((c,a) for role,c,a in frozen_arms() if role=="candidate")
    if src["design_sha256"] != design["design_sha256"]:
        raise ValueError("Frozen candidate differs")
    material = get_material(arm.link("forearm").genome.material_id)
    e = src["young_modulus_pa"]
    g = e/(2*(1+material.poisson_ratio))
    kappa = 5/6
    rows = []
    for scenario, data in src["scenarios"].items():
        for plane, key in (("deflection_y","inertia_about_z_m4"),("deflection_z","inertia_about_y_m4")):
            i = src[key]
            meshes = {}
            for n in (2,4,8,16,32):
                meshes[str(n)] = {name:frequency(n,src["length_m"],e*i,src["linear_mass_kg_m"],data["tip_mass_kg"],
                                  shear=kappa*g*src["area_m2"] if shear else None,
                                  rotary=src["density_kg_m3"]*i if rotary else 0.)
                                  for name,shear,rotary in (("classical",False,False),("shear_only",True,False),
                                                            ("rotary_only",False,True),("both",True,True))}
            rows.append(dict(scenario=scenario,plane=plane,tip_mass_kg=data["tip_mass_kg"],
                             analytical_classical_hz=data["modes"][plane]["frequency_hz"],frequency_hz=meshes))
    return dict(schema="daedalus.fixture_beam_convergence.v1",source_sha256=SOURCE,design_sha256=src["design_sha256"],
                poisson_ratio=material.poisson_ratio,assumed_isotropic_shear_modulus_pa=g,shear_area_factor=kappa,cases=rows,
                scope="Two transverse-displacement/section-rotation DOFs per node, exact static interpolation, "
                      "four-point consistent energy integration. Distributed rotary inertia is rho I per unit length. "
                      "Illustrative common effective shear area 5A/6 for both planes, uncalibrated for this hollow "
                      "section. Fixed clamp, translational tip mass only. Local wall deformation, distal rotary "
                      "inertia, joint compliance and damping omitted. Mesh convergence addresses discretization only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
