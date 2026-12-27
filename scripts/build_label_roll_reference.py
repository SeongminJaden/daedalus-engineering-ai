"""Build a source-only QA baseline for the pinned synthetic label-roll workcell."""
import argparse
import json

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.review_label_roll_connectivity import measure as connectivity
from scripts.review_label_roll_jaw_clearance import measure as jaw_bounds
from scripts.review_label_roll_projection import compare as projection
from scripts.review_label_roll_surface_gap import measure as surface_gap
from scripts.review_label_roll_texture_visibility import compare as visibility
from scripts.screen_label_roll_motion_camera import TIMES, offsets


def report(source):
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed synthetic reference")
    projected = projection(source)
    visible = visibility(source)
    if projected["status"] != "compared" or visible["status"] != "compared":
        raise ValueError("Incomplete reference registration")
    views = {}
    for view, rows in visible["views"].items():
        if [r["time_s"] for r in rows] != list(TIMES):
            raise ValueError("Changed view times")
        views[view] = [dict(time_s=r["time_s"], source_visible_cues=r["source_visible_cues"],
                            unresolved=r["unresolved"],
                            in_frame_probes=projected["views"][view][i]["source_in_frame"])
                       for i, r in enumerate(rows)]
    return dict(schema="daedalus.label_roll_source_reference.v1", source_sha256=SOURCE_SHA,
                source_bytes=len(source), jaw_x_bounds=jaw_bounds(source),
                sampled_surface_gaps=surface_gap(source), named_topology=connectivity(source),
                root_translations_m={str(t): {n: v.tolist() for n, v in offsets(source, t).items()}
                                     for t in TIMES},
                camera_views=views, service_result=False, spending_authorized=False,
                scope="Synthetic source baseline. Surface samples upper-bound distance; "
                      "camera cues use fixed pinhole rays and encoded RGB. No rendered "
                      "detection, service output or APP runtime was measured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    print(json.dumps(report(build()), sort_keys=True, indent=2, allow_nan=False))
