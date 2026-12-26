"""Static probe-seat comparison with translation of the entire robot in a fixed world."""
import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from . import embodiment_probe_forearm_redesign as redesign

seat = redesign.prior.seat
SOURCE = ("embodiment-probe-forearm-redesign-v1.json",
          "4c51eb99075267aebcfbd8d465e7dcbb785e4c0f434641e4f7d50c25a575abfd")
BASE_X_MM = (0,-50,50)


def mount_frames(x_mm, world_center):
    world_from_base = np.eye(4)
    world_from_base[0,3] = x_mm / 1000.
    base_center = np.linalg.solve(world_from_base, [*world_center,1.])[:3]
    return world_from_base, base_center


def audit():
    from . import embodiment_key_tray_20tick as sim
    pin = seat.data.dataset.pinned
    root = seat.data.dataset.ROOT
    design = pin(root/SOURCE[0],SOURCE[1])
    pfile,psha = redesign.prior.PARENT
    parent = pin(root/pfile,psha)
    file,sha = seat.data.horizon.PINS["4.1"]
    reed = pin(root/file,sha)
    body = reed["receipt"]["body"]
    donor = design["designs"]["donor"]
    old = parent["designs"]["4.1"]
    center = design["command"]["command_m"]
    if (design["sources"].get(pfile)!=psha or design["sources"].get(file)!=sha or
        design["command"]!=reed["legs"][0]["policy"] or center!=parent["task"]["center_m"]
        or body["policy_sha256"]!=design["policy_sha256"] or seat.data.digest(reed["release"])!=old["release_sha256"]):
        raise ValueError("Frozen command, target or donor release mismatch")
    bc = sim.source.radial.bc
    arm = sim.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),donor["section_mm"])
    if sim.source.transfer.wall.properties(arm)!=donor["properties"]:
        raise ValueError("Donor geometry or inertia changed")
    beam = sim.payload_trial.loaded.replay.SCHEDULE.parent.beam.beam
    measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    seed = reed["release"]["q_rad"]
    seal = seat.data.digest([SOURCE,center,BASE_X_MM,parent["task"],old["release_sha256"]])
    mounts = []
    for x in BASE_X_MM:
        transform, goal = mount_frames(x,center)
        rows = []
        for original in old["cases"]:
            pitch = original["pitch_deg"]
            rotation = Rotation.from_euler("y",pitch,degrees=True).as_matrix()
            ik = seat.solve_seeded(arm,goal,rotation,seed)
            screen = seat.evaluate(arm,ik["q_rad"],rotation,goal,measure,beam,body["selection_caps"],body["limits"])
            if x==0 and screen!=original["pose_candidate"]:
                raise ValueError("Identity mounting failed control parity")
            world_tool = transform @ forward_kinematics(arm,ik["q_rad"]).tool
            if abs(np.linalg.norm(world_tool[:3,3]-center)-screen["position_error_m"])>1e-12:
                raise ValueError("Inconsistent world/base residual")
            rows.append(dict(pitch_deg=pitch,ik=ik,screen=screen,world_tool=world_tool.tolist()))
        eligible = len(rows)==2 and all(r["screen"]["eligible"] for r in rows)
        mounts.append(dict(base_x_mm=x,world_from_base=transform.tolist(),target_base_m=goal.tolist(),
                           rows=rows,eligible=eligible))
    return dict(schema="daedalus.probe_base_translation.v1", sources=dict([SOURCE,(pfile,psha),(file,sha)]),
                protocol_sha256=seal,design_sha256=old["design_sha256"],seed_source_sha256=old["release_sha256"],
                policy_sha256=design["policy_sha256"],frozen_donor_command=design["command"],world_center_m=center,
                payload_kg=parent["task"]["payload_kg"],selection_caps=body["selection_caps"],mounts=mounts,
                eligible_offsets_mm=[m["base_x_mm"] for m in mounts if m["eligible"]],
                scope="World coincides with original base. Parallel translated mounts retain gravity direction. "
                      "Borrowed joint seed; changed-mount commissioning, policy requery, fixture stock and paths unassessed.")


if __name__=="__main__":
    print(seat.data.dataset.prior.encoded(audit()),end="")
