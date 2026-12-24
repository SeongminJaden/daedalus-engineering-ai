"""One inward 4.5 mm wall redesign evaluated on pinned straight arch preparation samples."""
import json
import numpy as np

from physics.dynamics.inertia import link_inertia
from . import embodiment_arch_preparation_waypoints as waypoint
from .embodiment_fixture_section_screen import section_arm

straight = waypoint.straight
parent = straight.parent
physics = parent.prior.physics
SHA = "6f7d0b8c369be4bde582152a80336474bd74271bd7924a63cefa7db2b826d170"
ARCHIVE = straight.ARCHIVE.with_name("embodiment-arch-preparation-wall-v1.json")


def properties(arm):
    beam = physics.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    return dict(design_sha256=parent.bc._digest(arm.model_dump(mode="json")), beam=beam,
                com_inertia_kg_m2=link_inertia(arm.link("forearm"), 2700.).tolist())


def audit():
    pin = parent.prior.source.pinned
    source = pin(straight.ARCHIVE, waypoint.SHA)
    controls = pin(waypoint.ARCHIVE, SHA)
    morph = pin(parent.ARCHIVE, straight.SHA)
    if controls["source_sha256"] != waypoint.SHA or source["source_sha256"] != straight.SHA:
        raise ValueError("Mismatched straight and waypoint controls")
    cases = {}
    for name, base in source["cases"].items():
        original = parent.bc._changed_forearm_length(parent.bc.build_arm(), morph["cases"][name]["forearm_change_m"])
        old = properties(original)
        sec = original.link("forearm").genome.section
        if old["design_sha256"] != base["design_sha256"] or (sec.outer_width_m,sec.outer_height_m,sec.wall_thickness_m) != (.05,.07,.004):
            raise ValueError("Unexpected baseline section or identity")
        arm = section_arm(original,(50,70,4.5))
        revised = properties(arm)
        measure = physics.schedule.stock_evaluator(arm)
        elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm")
        rows = []
        for control in base["rows"]:
            i = control["index"]
            q = np.array(control["q_rad"])
            load = physics.gravity.static_at(arm,revised["beam"],elbow,q,source["payload_kg"])
            pairs = measure(dict(tick=i,q_rad=q.tolist()))["pairs"]
            flags = straight.preparation.checks(arm,q,load,pairs,source["limits"])
            rows.append(dict(index=i,q_rad=q.tolist(),load=load,checks=flags,pair_count=len(pairs),
                             min_gap_mm=min(p["distance_mm"] for p in pairs),stock_sha256=parent.bc._digest(pairs),
                             failed_pairs=[p for p in pairs if p["status"]!="positive_gap"]))
        cases[name] = dict(control=old,revised=revised,rows=rows,summary=waypoint.summarize(rows),
                           straight_control=controls["cases"][name]["straight"],
                           waypoint_control_passes={k:v["sampled_pass"] for k,v in controls["cases"][name]["candidates"].items()},
                           policy_execution=None)
    return dict(schema="daedalus.arch_preparation_wall.v1",sources={waypoint.ARCHIVE.name:SHA,
                straight.ARCHIVE.name:waypoint.SHA,parent.ARCHIVE.name:straight.SHA},cases=cases,
                **{k:source[k] for k in ("task","policy_sha256","payload_kg","limits","rest_fixture_sha256")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
