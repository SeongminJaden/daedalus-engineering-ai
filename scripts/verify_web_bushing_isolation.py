"""Check whether a local static extraction preserves a selected WEB witness."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import isolate_web_bushing_finding as isolation


def verify(receipt, source, candidate, name, mechanism):
    if mechanism not in ("bore_clearance", "material"):
        raise ValueError("Unsupported mechanism")
    report, small_source, small_candidate = isolation.review(receipt, source, candidate, name)
    material = isolation.material
    src = material.binding(*material.parse(small_source), name)
    dst = material.binding(*material.parse(small_candidate), name)
    points = src[0].reshape(-1, 3).astype(float)
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    height = np.ptp(points[:, 1])
    before = isolation.bore.sections(src[0], center, height)
    after = isolation.bore.sections(dst[0], center, height)
    witness = isolation.texture.witness(src, dst)
    preserved = (before == report["source_sections"] and after == report["output_sections"]
                 and witness == report["texture_witness"])
    if not preserved:
        raise ValueError("Local extraction changed the registered measurements")
    if mechanism == "bore_clearance":
        findings = [dict(depth_fraction=a["depth_fraction"], source_um=a["clearance_um"],
                         output_um=b["clearance_um"])
                    for a, b in zip(before, after, strict=True)
                    if a["status"] == b["status"] == "measured"
                    and (b["clearance_um"] <= 0 or abs(b["clearance_um"] - a["clearance_um"]) > .5)]
    else:
        findings = ([dict(absolute_error=witness["absolute_error"], changed_channels=witness["changed_channels"])]
                    if witness["status"] == "measured" and any(witness["changed_channels"]) else [])
    return dict(schema="daedalus.web_bushing_isolation_check.v1",
                status="local_witness_preserved" if findings else "no_supported_witness",
                mechanism=mechanism, node=name, run_id=receipt["run_id"],
                source_sha256=report["source_sha256"], output_sha256=report["output_sha256"],
                isolated_source_sha256=report["isolated_source_sha256"],
                isolated_output_sha256=report["isolated_output_sha256"],
                measurements_preserved=preserved, findings=findings,
                service_provenance_verified=False, isolated_service_reproduction_verified=False,
                scope="Derived static files preserve local measurements only. The optimizer has not been rerun on the isolated input.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--node", required=True)
    p.add_argument("--mechanism", required=True, choices=("bore_clearance", "material"))
    args = p.parse_args()
    if args.candidate.stat().st_size > isolation.draft.MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    source, _ = isolation.material.build()
    print(json.dumps(verify(json.loads(args.receipt.read_text()), source, args.candidate.read_bytes(),
                            args.node, args.mechanism), indent=2, allow_nan=False))
