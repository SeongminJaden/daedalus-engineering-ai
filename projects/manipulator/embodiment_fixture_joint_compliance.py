"""Compare principal bending planes with the same dimensional rotational support."""
import json

from .embodiment_fixture_root_spring import BEAM_SHA, SOURCE, frequency, frozen

SPRING_SHA = "8b699784a3070b965fc60685ea18a4c78302ee398594764b9384d86fe2456cd4"


def study():
    beam = frozen("embodiment-fixture-bending-modes-v1.json", SOURCE)
    mesh = frozen("embodiment-fixture-beam-convergence-v1.json", BEAM_SHA)
    spring = frozen("embodiment-fixture-root-spring-v1.json", SPRING_SHA)
    length = beam["length_m"]
    ga = mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]*beam["area_m2"]
    tip = spring["tip_mass_kg"]
    rows = []
    for stiffness in (1e4, 1e5, 3e5, 1e6, 1e7, None):
        root = 0. if stiffness is None else length**2/stiffness
        planes = {}
        for plane, key in (("deflection_y","inertia_about_z_m4"),("deflection_z","inertia_about_y_m4")):
            inertia = beam[key]
            ei = beam["young_modulus_pa"]*inertia
            bending = length**3/(3*ei)
            shear = length/ga
            hz = frequency(32,length,ei,beam["linear_mass_kg_m"],tip,shear=ga,
                           rotary=beam["density_kg_m3"]*inertia,root_stiffness_nm_rad=stiffness)
            if stiffness is None and abs(hz/spring["planes"][plane]["rigid_frequency_hz"]-1)>2e-7:
                raise ValueError("Rigid limit differs from frozen model")
            planes[plane] = dict(bending_m_per_n=bending,shear_m_per_n=shear,root_rotation_m_per_n=root,
                                 total_m_per_n=bending+shear+root,first_frequency_hz=hz)
        rows.append(dict(root_model="rigid" if stiffness is None else "elastic",
                         stiffness_nm_rad=stiffness,planes=planes))
    return dict(schema="daedalus.fixture_joint_compliance.v1",design_sha256=beam["design_sha256"],
                source_sha256=SPRING_SHA,length_m=length,tip_mass_kg=tip,cases=rows,
                scope="Each row imposes the same dimensional root stiffness on both independent bending planes. "
                      "Tip compliance is incremental transverse translation per unit force at the tip, with fixed root "
                      "translation and a linear rotational spring. Frequency uses the frozen tip mass, 32 elements, "
                      "distributed rotary inertia and illustrative 5A/6 shear area. Stiffnesses are hypothetical.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
