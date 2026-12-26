"""Check whether the frozen workcell precision choice preserves motion tracks."""
import hashlib
import json
import zlib

from scripts import audit_complex_workcell_motion_return as motion
from scripts import screen_complex_bushing_quantization as quantize
from scripts import witness_complex_pin_clearance as clearance
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build

TRANSFER_SHA = "4ab0de34443244e90093be86ff95321432cc1c16b5db6c997a5facbd9c371e2c"
SOURCE = "complex-workcell-002.glb"


def static_view(blob):
    doc, data = parse(blob)
    doc.pop("animations", None)
    return encode(doc, data)


def audit():
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/complex-precision-transfer-v1.json"
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != TRANSFER_SHA:
        raise ValueError("Changed precision transfer record")
    transfer = json.loads(raw)
    if transfer["source"] != SOURCE or transfer["selected_bits"] != {"10": 0, "12": 0, "14": 36, "16": 0}:
        raise ValueError("Expected registered 14-bit choice on all bushings")
    animated, frozen = build()
    source_doc, source_bin = parse(animated)
    rows = {}
    for bits in (12, 14):
        candidate, shift = quantize.quantize(animated, bits)
        doc, data = parse(candidate)
        if doc.get("animations") != source_doc.get("animations"):
            raise ValueError("Animation metadata changed")
        track = motion.audit(candidate)["tracks"]
        if any(r["status"] != "channel_present" or r["max_error_mm"] != 0 for r in track.values()):
            raise ValueError("Position rounding changed registered motion")
        geometric = clearance.measure(SOURCE, static_view(candidate), with_camera=False)
        expected = transfer["fixed_controls"][str(bits)]
        if (geometric["changed_sign_samples"] != expected["changed_sign"]
                or geometric["unresolved_samples"] != expected["unresolved"]
                or max(r["max_metric_delta_um"] for r in geometric["nodes"]) != expected["max_metric_delta_um"]):
            raise ValueError("Animated geometry differs from registered static control")
        rows[str(bits)] = dict(sha256=hashlib.sha256(candidate).hexdigest(), glb_bytes=len(candidate),
                               zlib9_bytes=len(zlib.compress(candidate, 9)), max_vertex_shift_um=shift*1e6,
                               tracks=track, changed_sign=geometric["changed_sign_samples"],
                               unresolved=geometric["unresolved_samples"],
                               max_metric_delta_um=expected["max_metric_delta_um"])
    return dict(schema="daedalus.workcell_motion_precision.v1",
                source_sha256=hashlib.sha256(animated).hexdigest(), transfer_sha256=TRANSFER_SHA,
                source_glb_bytes=len(animated), source_zlib9_bytes=len(zlib.compress(animated, 9)),
                candidates=rows, scope="Local position rounding on static bushings of an animated synthetic scene. "
                "Translation tracks and sampled bushing metrics only. No service output or playback verified.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
