"""Measure registered static bushing geometry from an animated workcell."""
from scripts.audit_workcell_motion_return_quality import check_static_bushings
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import build, SHA
from scripts.review_workcell_motion_receipt import sha
from scripts.witness_complex_pin_clearance import measure


def measure_bound(source, candidate):
    _, reference = build()
    animated_doc, animated_bin = parse(source)
    static_doc, static_bin = parse(reference)
    unchanged = all(animated_doc.get(k) == static_doc.get(k) for k in
                    ("nodes", "meshes", "scenes", "materials", "images", "textures", "samplers"))
    unchanged &= all(animated_doc[k][:len(static_doc[k])] == static_doc[k] for k in ("accessors", "bufferViews"))
    if sha(reference) != SHA or not unchanged or animated_bin[:len(static_bin)] != static_bin:
        raise ValueError("Animated source does not resolve to registered static geometry")
    static = check_static_bushings(candidate)
    result = measure("complex-workcell-002.glb", static, with_camera=False)
    if result["source_sha256"] != SHA or result["candidate_sha256"] != sha(static):
        raise ValueError("Static witness identity mismatch")
    ranked = sorted((r for r in result["nodes"] if r["witness"] is not None),
                    key=lambda r: (-r["changed_sign"], r["node"]))
    return dict(static_source_sha256=SHA, static_output_sha256=sha(static),
                changed_sign_samples=result["changed_sign_samples"],
                unresolved_samples=result["unresolved_samples"], affected_nodes=len(ranked),
                witness=dict(node=ranked[0]["node"], **ranked[0]["witness"]) if ranked else None,
                scope="Sampled affine clearance signs on static bushings. "
                      "A sign change does not establish physical contact or service provenance.")
