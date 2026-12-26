"""Export one verified synthetic instanced workcell for manual WEB review."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_bushing_instances as instances

REPORT = Path("docs/physical_ai/web-bushing-instances-v1.json")
SCENE = Path("docs/physical_ai/web-instance-scene-v1.json")
REPORT_SHA = "f96fd5477ab44b8f484790f9466c2ebd61c5d7c6de595281872ac43d64529938"
SCENE_SHA = "9ebbf4841ab29807d80f809e0d19cdbeaa110938424678ec405175972f3b2a36"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def pinned(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError("Evidence digest mismatch")
    return json.loads(raw)


def build():
    report, scene = pinned(REPORT, REPORT_SHA), pinned(SCENE, SCENE_SHA)
    source, manifest = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    candidate, _ = instances.instance(base)
    if (manifest["glb_sha256"] != report["source_sha256"]
            or digest(base) != report["base_sha256"] or digest(candidate) != report["candidate_sha256"]
            or scene["base_sha256"] != digest(base) or scene["candidate_sha256"] != digest(candidate)
            or len(candidate) != report["candidate_bytes"]):
        raise ValueError("Candidate identity mismatch")
    if (not scene["geometry"] or not scene["camera_rows"]
            or any(r["max_vertex_error_m"] > instances.TOL_M for r in scene["geometry"])
            or any(any(k.split("_to_")[0] != k.split("_to_")[1] for k in r["transitions"])
                   for r in scene["camera_rows"])):
        raise ValueError("Scene evidence failed")
    return candidate


def export(path):
    candidate = build()
    with path.open("xb") as stream:
        stream.write(candidate)
    if digest(path.read_bytes()) != digest(candidate):
        raise ValueError("Export verification failed")
    return dict(file=str(path), bytes=len(candidate), sha256=digest(candidate),
                submission_authorized=False, service_result=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    print(json.dumps(export(parser.parse_args().output), indent=2))
