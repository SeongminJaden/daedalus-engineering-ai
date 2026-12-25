"""Test whether a dropped workcell pin channel is distinguishable locally."""
import json

from scripts.audit_complex_workcell_motion_return import audit as motion
from scripts.audit_web_pin_timing import compare as timing
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_occlusion_workcell import digest


def drop_channel(blob, name):
    if name not in TRACKS:
        raise ValueError("Unknown pin")
    doc, binary = parse(blob)
    clip, = doc["animations"]
    channels = clip["channels"]
    matches = [c for c in channels if doc["nodes"][c["target"]["node"]].get("name") == name
               and c["target"]["path"] == "translation"]
    if len(matches) != 1:
        raise ValueError("Expected exactly one pin translation")
    clip["channels"] = [c for c in channels if c is not matches[0]]
    return encode(doc, binary)


def audit():
    source, _ = build()
    variants = {"identity": source, **{f"drop_{name}": drop_channel(source, name) for name in TRACKS}}
    rows = {}
    for label, blob in variants.items():
        m, t = motion(blob), timing(blob)
        if (m["source_sha256"] != digest(source) or t["source_sha256"] != digest(source)
                or m["candidate_sha256"] != digest(blob) or t["supplied_sha256"] != digest(blob)):
            raise ValueError("Mismatched control measurements")
        rows[label] = dict(sha256=digest(blob), tracks=m["tracks"], timing=t["supplied"])
    return dict(schema="daedalus.web_single_pin_channel_control.v1", source_sha256=digest(source),
                threshold_mm=15, controls=rows,
                scope="Local removal of one translation channel at a time. Geometry bytes and "
                      "the other channel are retained. The lift threshold is illustrative. "
                      "No service output, contact or rendered detection is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
