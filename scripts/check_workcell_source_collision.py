"""Detect exact cross-source output identities in the pinned workcell pair."""
from scripts.check_complex_workcell_bore_resolution import PINS
from hashlib import sha256


def collisions(outputs):
    if not isinstance(outputs, dict) or any(name not in PINS for name in outputs):
        raise ValueError("Unknown workcell source")
    result = []
    for name, raw in outputs.items():
        if not isinstance(raw, bytes) or len(raw) > 256 * 1024 * 1024:
            raise ValueError("Expected a bounded GLB output")
        digest = sha256(raw).hexdigest()
        for other, source_sha in PINS.items():
            if other != name and digest == source_sha:
                result.append(dict(declared_source=name, output_matches_source=other,
                                   sha256=digest))
    return result
