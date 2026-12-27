"""Extract a static, identity-root bushing from a declared WEB return for local review."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import draft_web_bushing_issue as draft
from scripts.isolate_workcell_bushing import isolate
from scripts import review_workcell_bore_sections as bore
from scripts import review_workcell_texture_witness as texture
from scripts import study_workcell_packed_material as material


def review(receipt, source, candidate, name):
    draft.bind(receipt, source, candidate)
    a, ab = material.parse(source)
    b, bb = material.parse(candidate)
    src, dst = material.binding(a, ab, name), material.binding(b, bb, name)
    vertices = src[0].reshape(-1, 3).astype(float)
    center = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
    height = np.ptp(vertices[:, 1])
    original, returned = isolate(source, name), isolate(candidate, name)
    report = dict(schema="daedalus.web_bushing_isolation.v1", node=name,
                  source_sha256=material.digest(source), output_sha256=material.digest(candidate),
                  isolated_source_sha256=material.digest(original), isolated_output_sha256=material.digest(returned),
                  original_bytes=len(source), returned_bytes=len(candidate),
                  isolated_source_bytes=len(original), isolated_output_bytes=len(returned),
                  source_sections=bore.sections(src[0], center, height),
                  output_sections=bore.sections(dst[0], center, height),
                  texture_witness=texture.witness(src, dst),
                  service_provenance_verified=False, scope="Static named leaf only. Scene context and animation are excluded.")
    return report, original, returned


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--node", required=True)
    p.add_argument("--output-dir", type=Path, help="Optional new local directory for the two isolated GLBs")
    args = p.parse_args()
    if args.candidate.stat().st_size > draft.MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    source, _ = material.build()
    result, a, b = review(json.loads(args.receipt.read_text()), source, args.candidate.read_bytes(), args.node)
    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / "source.glb").write_bytes(a)
        (args.output_dir / "returned.glb").write_bytes(b)
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
