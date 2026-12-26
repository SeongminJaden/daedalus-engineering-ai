"""Mass-matched forearm section comparison on two original oriented probe-seat endpoints."""
import math

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from . import embodiment_probe_seat_seed_search as prior

SECTIONS = {"donor":(40.,80.,4.1), "narrow_tall":(32.,88.,4.1)}
MOUNTS = ("embodiment-probe-fixture-mounts-v1.json",
          "ce9a22b54f4c6bb2e25e7a533226b9064a968196774e94f57e5d66248e607d71")


def audit():
    from . import embodiment_key_tray_20tick as sim
    seat = prior.seat
    root = seat.data.dataset.ROOT
    pin = seat.data.dataset.pinned
    parent = pin(root/prior.PARENT[0],prior.PARENT[1])
    mounts = pin(root/MOUNTS[0],MOUNTS[1])
    file,sha = seat.data.horizon.PINS["4.1"]
    reed = pin(root/file,sha)
    source = parent["designs"]["4.1"]
    body = reed["receipt"]["body"]
    if (mounts["sources"][prior.PARENT[0]]!=prior.PARENT[1] or parent["task"]!=seat.TASK
            or source["policy"]!=reed["legs"][0]["policy"] or source["policy"]["command_m"]!=seat.TASK["center_m"]
            or source["release_sha256"]!=seat.data.digest(reed["release"]) or parent["policy_sha256"]!=body["policy_sha256"]):
        raise ValueError("Incompatible donor task or command")
    bc = sim.source.radial.bc
    blank = bc._changed_forearm_length(bc.build_arm(),-.02)
    wall = sim.source.transfer.wall
    arms = {name:wall.section_arm(blank,dims) for name,dims in SECTIONS.items()}
    properties = {name:wall.properties(arm) for name,arm in arms.items()}
    donor_prop = properties["donor"]
    if (donor_prop["design_sha256"]!=source["design_sha256"] or
            properties["narrow_tall"]["design_sha256"]==donor_prop["design_sha256"] or
            not math.isclose(properties["narrow_tall"]["beam"]["mass_kg"],donor_prop["beam"]["mass_kg"],abs_tol=1e-12,rel_tol=0)):
        raise ValueError("Expected distinct equal-mass sections")
    beam = sim.payload_trial.loaded.replay.SCHEDULE.parent.beam.beam
    options = {}
    for name,arm in arms.items():
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        props = properties[name]
        mass = reed["mass_kg"] + (props["beam"]["mass_kg"]-donor_prop["beam"]["mass_kg"])
        rows = []
        for old in source["cases"]:
            q = old["ik"]["q_rad"]
            rotation = Rotation.from_euler("y",old["pitch_deg"],degrees=True).as_matrix()
            if not np.array_equal(forward_kinematics(arms["donor"],q).tool,forward_kinematics(arm,q).tool):
                raise ValueError("Changed joint frames: original posture cannot be transferred")
            screen = seat.evaluate(arm,q,rotation,seat.TASK["center_m"],measure,beam,body["selection_caps"],body["limits"])
            if name=="donor" and screen!=old["pose_candidate"]:
                raise ValueError("Original gravity/beam/stock control differs")
            rows.append(dict(pitch_deg=old["pitch_deg"],donor_q_sha256=seat.data.digest(q),screen=screen))
        options[name] = dict(section_mm=SECTIONS[name],properties=props,mass_kg=mass,rows=rows,
                             eligible=mass<=body["mass_limit_kg"] and all(r["screen"]["eligible"] for r in rows))
    return dict(schema="daedalus.probe_forearm_redesign.v1",sources=dict([MOUNTS,prior.PARENT,(file,sha)]),
                task=seat.TASK,policy_sha256=parent["policy_sha256"],command=source["policy"],
                mass_limit_kg=body["mass_limit_kg"],selection_caps=body["selection_caps"],designs=options,
                eligible_designs=[k for k,v in options.items() if v["eligible"]],
                scope="Static design substitution at identical joint poses, with unchanged donor command; "
                      "changed-plant commissioning, approach, fixture-body clearance and fabrication unassessed.")


if __name__=="__main__":
    print(prior.seat.data.dataset.prior.encoded(audit()),end="")
