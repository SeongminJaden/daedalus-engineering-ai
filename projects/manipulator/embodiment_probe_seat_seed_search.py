"""Compare three registered alternative IK starts on the oriented 200 g probe seats."""
import math

from scipy.spatial.transform import Rotation

from . import embodiment_probe_seat_transfer as seat
from .embodiment_arch_abstention_postures import seeds

PARENT = ("embodiment-probe-seat-transfer-v1.json",
          "fb5de774ba1331c88bc8eafaf1c305c582de82d297cbcdebe6f444933c1c578f")
ROSTER = ("embodiment-arch-abstention-postures-v1.json",
          "ce98967cb2135aa40d7fd32b49d3d5265728d044bd517b5b66176618db0b70ca")


def attempt(name, seed, release, ik, screen):
    return dict(name=name, seed_rad=seed, ik=ik, screen=screen,
                joint_distance_rad=math.dist(ik["q_rad"],release) if ik else None,
                failures=[gate for gate,passed in screen["checks"].items() if not passed] if screen else ["seed_limits"])


def select(rows):
    return min((r for r in rows if not r["failures"] and r["screen"] and r["screen"]["eligible"]),
               key=lambda r:(r["joint_distance_rad"],r["name"]), default=None)


def audit():
    from . import embodiment_key_tray_20tick as sim
    pin = seat.data.dataset.pinned
    root = seat.data.dataset.ROOT
    parent = pin(root/PARENT[0],PARENT[1])
    registered = pin(root/ROSTER[0],ROSTER[1])
    expected = {tuple(a["name"] for a in r["attempts"]) for c in registered["cases"]
                for r in c["rows"] if r["attempts"]}
    if parent["task"] != seat.TASK or parent["sources"] != {k:list(v) for k,v in seat.data.horizon.PINS.items()}:
        raise ValueError("Changed task or source design roster")
    bc = sim.source.radial.bc
    donor = bc._changed_forearm_length(bc.build_arm(),-.02)
    beam = sim.payload_trial.loaded.replay.SCHEDULE.parent.beam.beam
    results = {}
    for wall, design in parent["designs"].items():
        file,sha = seat.data.horizon.PINS[wall]
        source = pin(root/file,sha)
        body = source["receipt"]["body"]
        release = source["release"]["q_rad"]
        arm = sim.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        if (sim.source.transfer.wall.properties(arm)["design_sha256"] != design["design_sha256"]
            or seat.data.digest(source["release"])!=design["release_sha256"]
            or body["policy_sha256"]!=parent["policy_sha256"] or design["policy"]["command_m"]!=seat.TASK["center_m"]):
            raise ValueError("Incompatible design, achieved release or policy command")
        alternatives = list(seeds(release))
        if expected != {tuple(name for name,_ in alternatives)}:
            raise ValueError("Unexpected IK seed roster")
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        cases = []
        for old in design["cases"]:
            if old["ik"]["seed_q_rad"]!=release:
                raise ValueError("Original IK seed differs from release")
            rows = [attempt("original",release,release,old["ik"],old["pose_candidate"])]
            rotation = Rotation.from_euler("y",old["pitch_deg"],degrees=True).as_matrix()
            for name,seed in alternatives:
                ik = screen = None
                if arm.within_limits(seed,tol=0.):
                    ik = seat.solve_seeded(arm,seat.TASK["center_m"],rotation,seed)
                    screen = seat.evaluate(arm,ik["q_rad"],rotation,seat.TASK["center_m"],measure,beam,
                                           body["selection_caps"],body["limits"])
                rows.append(attempt(name,seed,release,ik,screen))
            chosen = select(rows)
            cases.append(dict(pitch_deg=old["pitch_deg"],attempts=rows,selected=chosen["name"] if chosen else None))
        results[wall] = dict(design_sha256=design["design_sha256"],release_sha256=design["release_sha256"],cases=cases)
    return dict(schema="daedalus.probe_seat_seed_search.v1",sources=dict([PARENT,ROSTER]),task=seat.TASK,
                policy_sha256=parent["policy_sha256"],task_seal=parent["task_seal"],seed_rule=registered["seed_protocol"],
                selection="Minimum Euclidean joint change from achieved release among eligible endpoints; ties by seed name.",
                designs=results,scope="Static endpoint alternatives at reused seats; transition and contact unassessed.")


if __name__=="__main__":
    print(seat.data.dataset.prior.encoded(audit()),end="")
