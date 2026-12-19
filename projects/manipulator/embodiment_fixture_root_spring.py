"""Loaded candidate forearm sensitivity to elastic rotation at its fixed-position root."""
import json
from .embodiment_fixture_beam_convergence import SOURCE, frequency, frozen

BEAM_SHA = "141ec8608eaf35fc4bd12cfbfdb824a2e7c2affdecc9b0afc052698da0617af8"


def study():
    src = frozen("embodiment-fixture-bending-modes-v1.json",SOURCE)
    mesh = frozen("embodiment-fixture-beam-convergence-v1.json",BEAM_SHA)
    tip = src["scenarios"]["distal_links_and_payload"]["tip_mass_kg"]
    length = src["length_m"]
    planes = {}
    for ref in mesh["cases"]:
        if ref["scenario"] != "distal_links_and_payload":
            continue
        plane = ref["plane"]
        inertia = src["inertia_about_z_m4" if plane=="deflection_y" else "inertia_about_y_m4"]
        ei = src["young_modulus_pa"]*inertia
        def solve(n, stiffness):
            return frequency(n,length,ei,src["linear_mass_kg_m"],tip,
                             shear=mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]*src["area_m2"],
                             rotary=src["density_kg_m3"]*inertia, root_stiffness_nm_rad=stiffness)
        rigid = solve(32,None)
        if abs(rigid/ref["frequency_hz"]["32"]["both"]-1)>2e-7:
            raise ValueError("Rigid clamp differs from frozen beam")
        cases=[]
        for ratio in (0., .1, 1., 10., 100., 1000., 100000.):
            stiffness = ratio*ei/length
            f16, f32 = solve(16,stiffness), solve(32,stiffness)
            cases.append(dict(normalized_stiffness=ratio,stiffness_nm_rad=stiffness,frequency_16_hz=f16,
                              frequency_32_hz=f32,fraction_of_rigid=f32/rigid))
        planes[plane] = dict(stiffness_scale_nm_rad=ei/length,rigid_frequency_hz=rigid,cases=cases)
    return dict(schema="daedalus.fixture_root_spring.v1",source_sha256=BEAM_SHA,design_sha256=src["design_sha256"],
                tip_mass_kg=tip,planes=planes,scope="Fixed root translation, linear rotational spring about "
                "each bending axis independently. Equal normalized stiffness implies different physical "
                "stiffnesses in the two planes. A zero spring admits rigid rotation at zero frequency. "
                "Shear, rotary inertia, tip mass and material follow the frozen beam model. No measured joint stiffness.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
