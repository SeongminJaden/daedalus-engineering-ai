"""Predeclared virtual fixture mounting alternatives about the authenticated seat center."""
from scipy.spatial.transform import Rotation

from . import embodiment_probe_seat_seed_search as prior

SEEDS = ("embodiment-probe-seat-seed-search-v1.json",
         "4f39b98c96d4efc1152e2480c13efea64d027a563bbb6da467b8d183b5ed6b6f")
MOUNTS = (("original",0,0),("indexed",45,0),("inclined",45,-30))
PITCHES = (0.,15.)


def target_rotation(yaw, tilt, local_pitch):
    return (Rotation.from_euler("z",yaw,degrees=True) *
            Rotation.from_euler("y",tilt,degrees=True) *
            Rotation.from_euler("y",local_pitch,degrees=True)).as_matrix()


def qualifies(rows):
    return [r["local_pitch_deg"] for r in rows] == list(PITCHES) and all(r["screen"]["eligible"] for r in rows)


def audit():
    from . import embodiment_key_tray_20tick as sim
    seat = prior.seat
    root = seat.data.dataset.ROOT
    pin = seat.data.dataset.pinned
    seed_record = pin(root/SEEDS[0],SEEDS[1])
    parent = pin(root/prior.PARENT[0],prior.PARENT[1])
    if (seed_record["sources"].get(prior.PARENT[0])!=prior.PARENT[1] or seed_record["task_seal"]!=parent["task_seal"]
        or parent["task"]!=seat.TASK or list(PITCHES)!=parent["task"]["pitch_deg"]):
        raise ValueError("Prior seat or seed study mismatch")
    protocol = dict(mounts=MOUNTS,local_seats_deg=PITCHES,center_m=parent["task"]["center_m"],
                    frame="Rz(base yaw) Ry(mount tilt) Ry(local seat pitch); fixed common center",
                    seed="commissioned release for each design",required="both seats for same mounting and wall")
    seal = seat.data.digest([protocol,prior.PARENT,SEEDS])
    bc = sim.source.radial.bc
    donor = bc._changed_forearm_length(bc.build_arm(),-.02)
    beam = sim.payload_trial.loaded.replay.SCHEDULE.parent.beam.beam
    designs = {}
    for wall,old in parent["designs"].items():
        file,sha = seat.data.horizon.PINS[wall]
        source = pin(root/file,sha)
        arm = sim.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        spec = source["receipt"]["body"]
        if (sim.source.transfer.wall.properties(arm)["design_sha256"]!=old["design_sha256"]
            or seat.data.digest(source["release"])!=old["release_sha256"] or old["policy"]!=source["legs"][0]["policy"]
            or old["policy"]["command_m"]!=protocol["center_m"] or spec["policy_sha256"]!=parent["policy_sha256"]
            or spec["task"]["payload_kg"]!=seat.TASK["payload_kg"]):
            raise ValueError("Physical design, frozen command or release mismatch")
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        release = source["release"]["q_rad"]
        mounts = {}
        for name,yaw,tilt in MOUNTS:
            rows = []
            for pitch,control in zip(PITCHES,old["cases"],strict=True):
                if control["pitch_deg"]!=pitch or control["ik"]["seed_q_rad"]!=release:
                    raise ValueError("Wrong original seat or seed")
                rotation = target_rotation(yaw,tilt,pitch)
                if name=="original":
                    ik,screen=control["ik"],control["pose_candidate"]
                else:
                    ik = seat.solve_seeded(arm,protocol["center_m"],rotation,release)
                    screen = seat.evaluate(arm,ik["q_rad"],rotation,protocol["center_m"],measure,beam,
                                           spec["selection_caps"],spec["limits"])
                rows.append(dict(local_pitch_deg=pitch,target_rotation_base=rotation.tolist(),ik=ik,screen=screen))
            mounts[name]=dict(rows=rows,eligible=qualifies(rows))
        designs[wall]=dict(design_sha256=old["design_sha256"],release_sha256=old["release_sha256"],mounts=mounts)
    common=[name for name,_,_ in MOUNTS if all(d["mounts"][name]["eligible"] for d in designs.values())]
    return dict(schema="daedalus.probe_fixture_mounts.v1",sources=dict([prior.PARENT,SEEDS]),
                model_sha256=parent["policy_sha256"],protocol=protocol,protocol_sha256=seal,
                designs=designs,common_eligible_mounts=common,
                scope="Reused synthetic center and policy command. Fixture mounting is hypothetical. "
                      "Only robot stock and loaded endpoint statics evaluated; fixture body, approach and contact unassessed.")


if __name__=="__main__":
    print(prior.seat.data.dataset.prior.encoded(audit()),end="")
