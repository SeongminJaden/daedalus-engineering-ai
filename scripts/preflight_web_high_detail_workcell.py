"""Preflight the authored high-detail workcell against archived WEB evidence."""
import hashlib
import io
import json
from pathlib import Path

import trimesh

from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.check_complex_workcell_bore_resolution import PINS as GLB_PINS

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
BORE = "complex-workcell-bore-resolution-source-v1.json"
BORE_SHA = "760b3cbffa75e08fbba69ad53deda6eec0ebbd0d9ba9cb60476a2b4892da28c6"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def pinned(name, expected):
    raw = (ROOT / name).read_bytes()
    if sha(raw) != expected:
        raise ValueError(f"Changed pinned source: {name}")
    return raw


def inventory(raw):
    if len(raw) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    scene = trimesh.load_scene(io.BytesIO(raw), file_type="glb", process=False)
    nodes = sorted(scene.graph.nodes_geometry)
    return dict(bytes=len(raw), nodes=len(nodes),
                triangles=sum(len(scene.geometry[scene.graph[n][1]].faces) for n in nodes),
                bushings=sum(n.startswith("bushing-") for n in nodes))


def summarize_bores(report, source_hashes):
    cases = report["cases"]
    if len(cases) != 2 or [c["sha256"] for c in cases] != source_hashes:
        raise ValueError("Bore evidence does not match the pinned sources")
    rows = [c["bushings"] for c in cases]
    names = [[r["name"] for r in group] for group in rows]
    if len(names[0]) != 36 or len(set(names[0])) != 36 or names[0] != names[1]:
        raise ValueError("Bore roster mismatch")
    return [dict(min_radial_clearance_um=min(r["radial_clearance_um"] for r in group),
                 max_radial_clearance_um=max(r["radial_clearance_um"] for r in group))
            for group in rows]


def preflight():
    sources = [pinned(name, digest) for name, digest in GLB_PINS.items()]
    hashes = [sha(raw) for raw in sources]
    bore = json.loads(pinned(BORE, BORE_SHA))
    clearance = summarize_bores(bore, hashes)
    history = web_sources()
    exact = [sorted(job for job, value in history.items() if value == digest) for digest in hashes]
    if 400 not in exact[0] or exact[1]:
        raise ValueError("Historical input identities changed; review the trial")
    stats = [inventory(raw) for raw in sources]
    if any(s["nodes"] != 147 or s["bushings"] != 36 for s in stats):
        raise ValueError("Unexpected workcell roster")
    if [s["triangles"] for s in stats] != [167370, 499146]:
        raise ValueError("Unexpected workcell complexity")
    return dict(schema="daedalus.web_high_detail_preflight.v1",
                inputs=[dict(sha256=h, inventory=s, archived_exact_jobs=j, mid_bore=c)
                        for h, s, j, c in zip(hashes, stats, exact, clearance, strict=True)],
                candidate_archived_scene_check=archived_scene_matches(sources[1], history),
                indexed_job_count=len(history), bore_evidence_sha256=BORE_SHA,
                historical_draft_reference="731 (observed 2026-12-24; current state unverified)",
                live_jobs_verified=False, quote_verified=False, balance_verified=False,
                submission_authorized=False,
                scope="Authored source inventories and pinned mid-bore measurements only. "
                      "The high-detail asset derives from job 400's source. Historical hash misses "
                      "do not establish live novelty or an available draft. No WEB return was measured.")


if __name__ == "__main__":
    print(json.dumps(preflight(), indent=2, allow_nan=False))
