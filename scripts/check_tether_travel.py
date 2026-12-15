"""Screen the original clamp route and a shorter folded-to-tilted transfer."""
import json
from itertools import product
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity, read_bom


def study(data):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses, masses = read("mount-poses"), read("flex-masses")
    limits = read("installation")["cable_clearance"]["routes"]["harness"]["translation_limits_m"]
    shifts = list(product(*zip(*limits)))
    rows = []
    for route, anchor, rest in [
        (["extended","folded","primary","tilted","extended"], [.60,.20,.25], .50),
        (["folded","tilted"], [.20,0,-.20], .32),
        (["folded","tilted"], [.20,0,-.20], .35),
    ]:
        for intervals in (1, 20, 100, 200):
            # Each tether is one alternative installation of the same clamp.
            # Only geometric path results are used, never the combined forces.
            leads = [dict(name=str(i), point_m=[.11+x,-.063335+y,z], anchor_world_m=anchor,
                          rest_length_m=rest, stiffness_n_m=.5, max_extension_m=.15, max_tension_n=.08)
                     for i,(x,y,z) in enumerate(shifts)]
            spec = dict(waypoints=route, intervals_per_segment=intervals)
            load = dict(read("static-loads"),spring_tethers=leads,spring_tether_path=spec)
            result = drive_mount_gravity(bom,masses,poses,static_loads=load)["static_holding"]["spring_tether_path"]
            peaks = result["tethers"]
            key = max(peaks,key=lambda k:peaks[k]["length_m"])
            rows.append(dict(**spec,anchor_world_m=anchor,rest_length_m=rest,
                             samples=result["samples_evaluated"],passing_corners=sum(v["passes"] for v in peaks.values()),
                             worst_shift_m=shifts[int(key)],peak=peaks[key]))
    return rows


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
