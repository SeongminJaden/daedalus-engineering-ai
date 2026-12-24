"""Finite joint rest/section choices for two previously initialized arch arms."""
import json
import math

import numpy as np
from . import embodiment_arch_preparation_sections as sections

wall = sections.wall
SHA = "c084cb0fa76cbad05b476b93d59abdeaa48ade889714dcadb1dfb714e51e0b93"
ARCHIVE = sections.ARCHIVE.with_name("embodiment-arch-commissioning-rest-v1.json")
REST = {"folded": [0., 0., 1.2, 0., -1.4, 0.],
        "raised_folded": [0., -.8, 1.2, 0., -1.4, 0.]}
OPTIONS = ("original", "40x80x3.5")
INTERVALS = 16


def result(rows, start, end, mass, reuse):
    summary = wall.waypoint.summarize(rows)
    return dict(summary=summary, start_rad=start, end_rad=end, mass_kg=mass,
                joint_distance_rad=math.dist(start,end), min_gap_mm=min(r["min_gap_mm"] for r in rows),
                peaks={k:max(r["load"][k] for r in rows) for k in ("torque_nm","stress_pa","displacement_m")},
                rows=None if reuse else rows, reused=reuse)


def select(options):
    passing = [k for k,v in options.items() if v["summary"]["sampled_pass"]]
    return min(passing,key=lambda k:(options[k]["mass_kg"], options[k]["joint_distance_rad"], k)) if passing else None


def audit():
    pin = wall.parent.prior.source.pinned
    source = pin(sections.ARCHIVE,SHA)
    straight = pin(wall.straight.ARCHIVE,wall.waypoint.SHA)
    morph = pin(wall.parent.ARCHIVE,wall.straight.SHA)
    if source["task"]!=morph["task"] or source["sources"][wall.straight.ARCHIVE.name]!=wall.waypoint.SHA:
        raise ValueError("Preparation lineage mismatch")
    cases = {}
    for name,case in source["cases"].items():
        donor = morph["cases"][name]
        end = donor["rows"][0]["run"]["start"]["q_rad"]
        original = wall.parent.bc._changed_forearm_length(wall.parent.bc.build_arm(),donor["forearm_change_m"])
        options = {}
        geometry = {}
        for label in OPTIONS:
            record = case["candidates"][label]
            arm = wall.section_arm(original, record["dimensions_mm"])
            props = wall.properties(arm)
            if props != record["properties"]:
                raise ValueError("Unmatched section or model identity")
            geometry[label] = props["design_sha256"]
            base = record["rows"] or straight["cases"][name]["rows"]
            if base[-1]["q_rad"] != end or base[0]["q_rad"] != straight["initial_q_rad"]:
                raise ValueError("Saved endpoints differ")
            # Retain 33-point parent verdict separately; sample even indices for comparison.
            common = [dict(r,index=i) for i,r in enumerate(base[::2])]
            mass = props["beam"]["mass_kg"]
            options[label+"/documented"] = result(common,common[0]["q_rad"],end,mass,True)
            options[label+"/documented"]["all_33_parent_pass"] = record["eligible"]
            for rest,start in REST.items():
                path = [dict(index=i,q_rad=((1-i/INTERVALS)*np.array(start)+i/INTERVALS*np.array(end)).tolist())
                        for i in range(INTERVALS+1)]
                rows = sections.evaluate(arm,props,path,source)
                if rows[-1]["load"] != base[-1]["load"] or rows[-1]["stock_sha256"] != base[-1]["stock_sha256"]:
                    raise ValueError("Policy start load or stock did not reproduce")
                options[label+"/"+rest] = result(rows,start,end,mass,False)
        cases[name] = dict(design_sha256=geometry,policy_donor_sha256=donor["design_sha256"],options=options,
                           selected=select(options),policy_start_q_rad=end)
    return dict(schema="daedalus.arch_commissioning_rest.v1", sources={sections.ARCHIVE.name:SHA,
                wall.straight.ARCHIVE.name:wall.waypoint.SHA,wall.parent.ARCHIVE.name:wall.straight.SHA},
                cases=cases,intervals=INTERVALS,assumed_rest_qd_rad_s=[0.]*6,
                selection="Per arm, passing samples first, then minimum forearm mass, joint distance, lexical option ID.",
                **{k:source[k] for k in ("task","limits","payload_kg","policy_sha256","rest_fixture_sha256")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
