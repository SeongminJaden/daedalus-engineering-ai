"""Paired static transfer of rectangular and square forearms at two fixed base locations."""
import math

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from . import embodiment_probe_base_translation as prior

BASE = ("embodiment-probe-base-translation-v1.json",
        "3c757d3537d9a0b5fd1daf3c7fbae3a332e99e7092f76b558b843b659f7e8473")
SECTIONS = {"rectangle":[40,80,4.1],"square":[60,60,4.1]}
OFFSETS = (0,-50)


def audit():
    from . import embodiment_key_tray_20tick as sim
    data = prior.seat.data
    pin = data.dataset.pinned
    root = data.dataset.ROOT
    base = pin(root/BASE[0],BASE[1])
    design = pin(root/prior.SOURCE[0],prior.SOURCE[1])
    name,sha = data.horizon.PINS["4.1"]
    reed = pin(root/name,sha)
    body = reed["receipt"]["body"]
    donor = design["designs"]["donor"]
    if (base["sources"].get(prior.SOURCE[0]) != prior.SOURCE[1] or base["sources"].get(name)!=sha
        or donor["properties"]["design_sha256"]!=base["design_sha256"] or
        base["frozen_donor_command"]!=reed["legs"][0]["policy"] or
        base["seed_source_sha256"]!=data.digest(reed["release"]) or
        base["world_center_m"]!=base["frozen_donor_command"]["command_m"]):
        raise ValueError("Incompatible design, release or world command")
    bc = sim.source.radial.bc
    blank = bc._changed_forearm_length(bc.build_arm(),-.02)
    beam = sim.payload_trial.loaded.replay.SCHEDULE.parent.beam.beam
    wall = sim.source.transfer.wall
    cases = []
    for form,dims in SECTIONS.items():
        arm = wall.section_arm(blank,dims)
        prop = wall.properties(arm)
        if form=="rectangle" and prop!=donor["properties"]:
            raise ValueError("Changed donor geometry")
        delta_mass = prop["beam"]["mass_kg"]-donor["properties"]["beam"]["mass_kg"]
        if abs(delta_mass)>1e-12:
            raise ValueError("Changed mass in matched comparison")
        mass = donor["mass_kg"]+delta_mass
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        for offset in OFFSETS:
            control, = [m for m in base["mounts"] if m["base_x_mm"]==offset]
            transform,goal = prior.mount_frames(offset,base["world_center_m"])
            if control["target_base_m"]!=goal.tolist() or control["world_from_base"]!=transform.tolist():
                raise ValueError("Changed base placement")
            rows = []
            for r in control["rows"]:
                pitch = r["pitch_deg"]
                q = r["ik"]["q_rad"]
                rot = Rotation.from_euler("y",pitch,degrees=True).as_matrix()
                tool = transform @ forward_kinematics(arm,q).tool
                if not np.array_equal(tool,r["world_tool"]):
                    raise ValueError("Cannot reuse joint configuration after kinematic change")
                screen = prior.seat.evaluate(arm,q,rot,goal,measure,beam,body["selection_caps"],body["limits"])
                if form=="rectangle" and screen!=r["screen"]:
                    raise ValueError("Original stock or load screen mismatch")
                rows.append(dict(pitch_deg=pitch,q_sha256=data.digest(q),screen=screen,
                                 world_position_error_m=math.dist(tool[:3,3],base["world_center_m"])))
            eligible = ([r["pitch_deg"] for r in rows]==[0.,15.] and mass<=design["mass_limit_kg"]
                        and all(r["screen"]["eligible"] for r in rows))
            cases.append(dict(form=form,base_x_mm=offset,properties=prop,assembly_mass_kg=mass,
                              rows=rows,eligible=eligible))
    return dict(schema="daedalus.probe_mount_section_pair.v1",sources=dict([BASE,prior.SOURCE,(name,sha)]),
                protocol_sha256=data.digest([BASE,OFFSETS,SECTIONS]),sections_mm=SECTIONS,
                policy_sha256=base["policy_sha256"],command=base["frozen_donor_command"],payload_kg=base["payload_kg"],
                world_center_m=base["world_center_m"],caps=body["selection_caps"],mass_limit_kg=design["mass_limit_kg"],
                cases=cases,eligible_options=[[c["form"],c["base_x_mm"]] for c in cases if c["eligible"]],
                scope="Reused world poses and frozen command; equal-section-area design substitution at identical joint states. "
                      "Commissioning on new mounts, routes, fixture contact and fabrication unassessed.")


if __name__=="__main__":
    print(prior.seat.data.dataset.prior.encoded(audit()),end="")
