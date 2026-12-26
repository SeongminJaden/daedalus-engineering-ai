"""Export one hash-verified synthetic WEB candidate for manual review."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts import screen_web_workcell_channel_spacing as spacing
from scripts.prepare_animated_slide import parse

CHOICE = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-channel-spacing-choice-v1.json"
CHOICE_SHA = "0c4df7b2ab7b0d4d33eaf0a86f5726c03b90f69e92166fd406e80cf8f9f84bbc"


def candidate():
    raw = CHOICE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CHOICE_SHA:
        raise ValueError("Changed channel decision")
    choice = json.loads(raw)
    source, _ = spacing.build()
    if spacing.digest(source) != choice["source_sha256"]:
        raise ValueError("Changed workcell source")
    selected, = [o for o in choice["options"] if o["sha256"] == choice["selected_sha256"]
                 and o["status"] == "passed"]
    blob = spacing.variant(source, selected["rail_z_m"], selected["pin_z_m"])
    if spacing.digest(blob) != selected["sha256"]:
        raise ValueError("Changed selected GLB")
    doc, _ = parse(blob)
    clip, = doc["animations"]
    manifest = dict(schema="daedalus.web_channel_candidate.v1", source_sha256=spacing.digest(source),
                    decision_sha256=CHOICE_SHA, glb_sha256=spacing.digest(blob), bytes=len(blob),
                    rail_z_m=selected["rail_z_m"], pin_z_m=selected["pin_z_m"],
                    animation_channels=len(clip["channels"]),
                    provenance="Synthetic workcell placement derived from the pinned repository source",
                    service_job=None, credit_quote=None, service_result=None)
    return blob, manifest


def export(directory):
    blob, manifest = candidate()
    directory = Path(directory)
    glb, receipt = directory / "channel-candidate.glb", directory / "source-manifest.json"
    if glb.exists() or receipt.exists():
        raise FileExistsError("Candidate or manifest already exists")
    directory.mkdir(parents=True, exist_ok=True)
    with glb.open("xb") as f:
        f.write(blob)
    with receipt.open("x") as f:
        json.dump(manifest, f, indent=2, allow_nan=False)
        f.write("\n")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(export(args.output_dir), indent=2))
