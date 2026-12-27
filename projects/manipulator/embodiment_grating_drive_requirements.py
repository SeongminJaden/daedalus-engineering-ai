"""Catalog shoulder-drive and signed auxiliary torque requirements at prescribed holds."""
import hashlib
import math
from dataclasses import asdict
from pathlib import Path
from drivetrain import sourced
from . import interfaces
from . import embodiment_demo_pose_drive as catalog
from . import embodiment_two_datum_design_search as prior

io = prior.io
SOURCE = ("embodiment-grating-deep-section-v1.json","68f69025d00b12368d89901691a7c61746750c96ff9b1ddf07e60e97f1a880f2")
DRIVES = (*catalog.IDS,"cubemars_ak70_10_kv100")


def assist_interval(demands,cap):
    """Intersect |required torque - applied assistance| <= cap at each specified pose."""
    if not demands or not math.isfinite(cap) or cap <= 0 or not all(math.isfinite(x) for x in demands):
        raise ValueError("Missing signed demands or invalid cap")
    low,high = max(demands)-cap,min(demands)+cap
    return [low,high] if low<=high else None


def audit():
    if hashlib.sha256(Path(sourced.__file__).read_bytes()).hexdigest()!=catalog.CATALOG_SHA:
        raise ValueError("Catalog content changed")
    doc = io.read(io.choice.ROOT,SOURCE)
    cases = doc["cases"]
    current = cases[0]["candidate"]
    beam_mass = cases[0]["candidate_props"]["beam"]["mass_kg"]
    if any(c["candidate"]!=current or not c["gates"]["mass"] or c["candidate_props"]["beam"]["mass_kg"]!=beam_mass for c in cases):
        raise ValueError("Expected same deep-section assembly")
    if not math.isclose(beam_mass+sourced.sourced_motor(current["drive"]).mass_kg,current["mass_kg"]):
        raise ValueError("Inconsistent mass basis")
    cap = doc["caps"]["requested_torque_nm"]
    holds = []
    for c in cases:
        for stage,pose in c["poses"].items():
            tau = pose["hold"]["holding_nm"]
            if len(tau)!=6 or max(abs(x) for x in tau)!=pose["hold"]["torque_nm"] or abs(tau[1])!=pose["hold"]["torque_nm"]:
                raise ValueError("Archived peak is not the second joint")
            holds.append(dict(donor=c["donor"],stage=stage,q_rad=pose["q_rad"],shoulder_nm=tau[1],
                              remaining_peak_nm=max(abs(x) for i,x in enumerate(tau) if i!=1),
                              structural_and_stock_pass=all(pose["checks"][k] for k in ("stress_pa","displacement_m","stock","travel","position"))))
    demands = [r["shoulder_nm"] for r in holds]
    peak = max(map(abs,demands))
    parts = {}
    for pid in DRIVES:
        m = sourced.sourced_motor(pid)
        m.check_provenance()
        if m.nominal_voltage_v!=48:
            raise ValueError("Unmatched catalog bus voltage")
        mass = beam_mass+m.mass_kg
        margins = dict(mass_kg=doc["caps"]["mass_kg"]-mass,registered_output_nm=cap-peak,
                       nominal_output_nm=m.nominal_torque_nm-peak,nominal_speed_rad_s=m.nominal_speed_rad_s)
        faces = {name:interfaces.face_for(pid,name) for name in ("housing","output")}
        parts[pid] = dict(part=m.part_number,ratio=m.gear_ratio,drive_mass_kg=m.mass_kg,forearm_plus_drive_kg=mass,
                          rated_output_nm=m.nominal_torque_nm,rated_speed_rad_s=m.nominal_speed_rad_s,
                          ideal_reflected_rotor_kg_m2=None if m.rotor_inertia_kg_m2 is None else m.rotor_inertia_kg_m2*m.gear_ratio**2,
                          outer_diameter_m=m.outer_diameter_m,axial_length_m=m.axial_length_m,
                          mounting_faces={k:asdict(v.source) if v else None for k,v in faces.items()},
                          documents=[asdict(d) for d in m.documents],value_sources=[asdict(v) for v in m.value_sources],
                          margins=margins,passes_known_limits=all(v>=0 for v in margins.values()) and all(h["structural_and_stock_pass"] for h in holds),
                          installed_fit=None,thermal_hold_duration_s=None,moving_torque_speed_qualified=None)
    return dict(schema="daedalus.grating_drive_requirements.v1",sources=dict((SOURCE,("drivetrain/sourced.py",catalog.CATALOG_SHA))),
                candidate=current,forearm_mass_kg=beam_mass,payload_kg=doc["payload_kg"],registered_caps=doc["caps"],
                holds=holds,positive_assist_convention="acts in positive shoulder torque direction",
                allowable_constant_assist_nm=assist_interval(demands,cap),parts=parts,
                scalar_candidates=[pid for pid,p in parts.items() if p["passes_known_limits"]],qualified_installed_drive=None,
                scope="Four stationary poses of one arm, two matched donor histories. Zero angular speed and acceleration. "
                      "Catalog torque and speed are separate rated output references. Replacement drive housing mass is assumed "
                      "supported on the proximal side for fixed-load comparison. Forearm-plus-drive mass omits the rest of the "
                      "robot and any adapter. Mount fit, installed duty and moving performance are unknown. Signed assistance "
                      "is a joint torque requirement; real transmission, added loads and spring geometry remain unassessed.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
