"""Bind declared paired 3DGS conversions before comparing local meshes."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts import compare_3dgs_mesh_pair as geometry
from scripts import check_app_session_receipt as cloud
from scripts import audit_3dgs_editor_return as source
from scripts.bind_beta_evidence_receipt import amount, sha


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def review(receipts, meshes, camera_bytes, clouds=None):
    if set(receipts) != {"present", "absent"} or set(meshes) != set(receipts) or not camera_bytes:
        raise ValueError("Two declared runs and the actual camera file are required")
    if digest(geometry.fixture.encode()) != source.SOURCE_SHA:
        raise ValueError("Changed source")
    camera_sha = digest(camera_bytes)
    track = receipts["present"].get("track")
    if track not in ("web", "app"):
        raise ValueError("Unknown track")
    runs, sessions, signature = set(), set(), None
    for mode in ("present", "absent"):
        row = receipts[mode]
        if (row.get("schema") != "daedalus.beta_run_receipt.v1" or row.get("track") != track
                or row.get("status") != "completed" or row.get("input_sha256") != source.SOURCE_SHA
                or row.get("output_sha256") != digest(meshes[mode])
                or row.get("camera_mode") != mode or row.get("camera_sha256") != (camera_sha if mode == "present" else None)
                or row.get("frame") != "fixture_world_m" or row.get("units") != "m"):
            raise ValueError("Run identity, camera or coordinate frame mismatch")
        for key in ("run_id", "build", "preset", "receipt_reference"):
            if not isinstance(row.get(key), str) or not row[key].strip():
                raise ValueError("Missing " + key)
        run_id = row["run_id"]
        if run_id in runs:
            raise ValueError("Distinct runs required")
        runs.add(run_id)
        sig = (row["build"], row["preset"], sha(row.get("settings_sha256")))
        if signature is not None and signature != sig:
            raise ValueError("Build or settings differ")
        signature = sig
        if amount(row.get("posted_debit")) > amount(row.get("quoted_credits")):
            raise ValueError("Debit exceeds quote")
        amount(row.get("elapsed_seconds"))
        if track == "app":
            sid = row.get("cloud_session_id")
            if not isinstance(sid, str) or not sid or sid in sessions or clouds is None or sid not in clouds:
                raise ValueError("Distinct closed cloud sessions required")
            sessions.add(sid)
            raw = clouds[sid]
            if digest(raw) != row.get("cloud_receipt_sha256"):
                raise ValueError("Cloud receipt hash mismatch")
            record = json.loads(raw)
            checked = cloud.review(record)
            if (checked["status"] != "declared_closed" or record.get("session_id") != sid
                    or not row.get("cloud_run_id") or record.get("run_id") != row["cloud_run_id"]):
                raise ValueError("Cloud closure or run identity unverified")
    if track == "app" and (set(clouds) != sessions or
                           len({receipts[m]["cloud_run_id"] for m in receipts}) != 2):
        raise ValueError("Distinct cloud runs required")
    return dict(schema="daedalus.3dgs_mesh_pair_review.v1", track=track,
                run_ids={m: receipts[m]["run_id"] for m in receipts}, camera_sha256=camera_sha,
                comparison=geometry.compare(meshes["present"], meshes["absent"]),
                evidence_authenticity_verified=False, spending_authorized=False,
                scope="Declared matching receipts and local geometry only. Camera format compatibility, "
                      "service provenance and actual conversion conditions require manual verification.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path, help="Private JSON containing receipts and file paths")
    a = p.parse_args()
    manifest = json.loads(a.manifest.read_bytes())
    root = a.manifest.parent
    read = lambda name: (root / name).read_bytes()
    meshes = {}
    for mode, name in manifest["meshes"].items():
        path = root / name
        if path.stat().st_size > geometry.MAX_BYTES:
            p.error("Mesh exceeds local size limit")
        meshes[mode] = path.read_bytes()
    clouds = {sid: read(path) for sid, path in manifest.get("clouds", {}).items()}
    print(json.dumps(review(manifest["receipts"], meshes, read(manifest["camera_file"]), clouds or None),
                     indent=2, allow_nan=False))
