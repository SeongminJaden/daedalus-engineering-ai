"""Construct an isolated interpolation control without changing GLB samples."""
import argparse
import json
from pathlib import Path

from scripts import prepare_workcell_tag_turn as tag


def build():
    source = tag.build()
    receipt = tag.report(source)
    expected = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    if receipt != expected:
        raise ValueError("Unexpected tag source")
    doc, raw = tag.parse(source)
    clip, = doc["animations"]
    channel, = [c for c in clip["channels"] if c["target"]["path"] == "rotation"
                and doc["nodes"][c["target"]["node"]]["name"] == "tag17-pivot"]
    index = channel["sampler"]
    if sum(c["sampler"] == index for c in clip["channels"]) != 1:
        raise ValueError("Shared sampler would change other tracks")
    clip["samplers"][index]["interpolation"] = "STEP"
    control = tag.encode(doc, raw)
    return control, dict(schema="daedalus.tag_turn_step_control.v1",
                         source_sha256=tag.sha(source), control_sha256=tag.sha(control),
                         binary_sha256=tag.sha(raw), sampler=index, bytes=len(control),
                         scope="Synthetic local interpolation ablation. No service output.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    blob, result = build()
    if args.output:
        with args.output.open("xb") as stream:
            stream.write(blob)
    print(json.dumps(result, indent=2))
