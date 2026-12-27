"""Screen manually transcribed volume metrics on two archived WEB controls."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_hollow_block import containment_margin_mm

ROOT = Path(__file__).resolve().parents[1]
PAIRS = {
    388: ("surface-web-388.json", "surface-web-001/surface-128-512.glb",
          "surface-web-001/surface-128-512_glb.low.glb"),
    386: ("hollow-block-web-386.json", "hollow-block-001/hollow-block.glb",
          "hollow-block-001/hollow-block_glb.low.glb"),
}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def eligibility(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError("Invalid mesh")
    f = np.asarray(mesh.faces)
    edges = np.sort(np.concatenate((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]])), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    result = dict(boundary_edges=int(sum(counts == 1)), nonmanifold_edges=int(sum(counts > 2)),
                  winding_consistent=bool(mesh.is_winding_consistent), volume_cm3=None)
    if not mesh.is_watertight:
        return dict(result, status="unavailable_open_or_nonmanifold")
    if not mesh.is_winding_consistent or np.any(mesh.area_faces <= 1e-20):
        return dict(result, status="unresolved_orientation_or_degeneracy")
    parts = mesh.split(only_watertight=False, repair=False)
    if len(parts) == 1:
        if mesh.volume <= 0:
            return dict(result, status="unresolved_signed_volume")
    elif len(parts) == 2:
        try:
            if containment_margin_mm(parts) <= 0:
                return dict(result, status="unresolved_shell_containment")
        except ValueError:
            return dict(result, status="unresolved_shell_containment")
    else:
        return dict(result, status="unresolved_shell_containment")
    volume = float(mesh.volume * 1e6)
    if not math.isfinite(volume) or volume <= 0:
        return dict(result, status="unresolved_signed_volume")
    return dict(result, status="eligible_signed_volume_screen", volume_cm3=volume,
                shells=len(parts))


def pair(job, asset_root=ROOT / "artifacts/beta"):
    if job not in PAIRS:
        raise ValueError("Unknown archived job")
    record_name, source_path, returned_path = PAIRS[job]
    record = json.loads((ROOT / "docs/physical_ai" / record_name).read_bytes())
    out = {}
    for label, path in (("source", source_path), ("returned", returned_path)):
        blob = (Path(asset_root) / path).read_bytes()
        if digest(blob) != record[label]["sha256"]:
            raise ValueError("Archived mesh identity changed")
        out[label] = dict(sha256=digest(blob), **eligibility(blob))
    statuses = {r["status"] for r in out.values()}
    expected = ("unavailable" if "unavailable_open_or_nonmanifold" in statuses else
                "numeric" if statuses == {"eligible_signed_volume_screen"} else "unresolved")
    return dict(job=job, meshes=out, expected_volume=expected)


def evaluate(evidence, display=None):
    job = evidence["job"]
    result = dict(schema="daedalus.beta_volume_report_screen.v1", **evidence,
                  display_status="not_reviewed", service_fix_verified=False,
                  scope="Archived mesh eligibility and manually transcribed display only. "
                        "No self-intersection or material certification; no service rerun.")
    if display is None:
        return result
    if display.get("job") != job or any(display.get(k+"_sha256") != evidence["meshes"][k]["sha256"]
                                        for k in ("source", "returned")):
        raise ValueError("Display does not match archived pair")
    expected = evidence["expected_volume"]
    volume = display.get("volume_change_percent")
    reason = display.get("volume_unavailable_reason")
    def numeric(x):
        return type(x) in (int, float) and math.isfinite(x)
    if expected == "unavailable":
        valid_volume = volume is None and isinstance(reason, str) and bool(reason.strip())
    elif expected == "numeric":
        # The reviewer must declare the displayed precision in percentage points.
        # Agreement is with our signed-volume estimator, not a service guarantee.
        decimals = display.get("volume_change_decimals")
        source, returned = (evidence["meshes"][k]["volume_cm3"] for k in ("source", "returned"))
        valid_volume = (numeric(volume) and type(decimals) is int and 0 <= decimals <= 6
                        and numeric(source) and source > 0 and numeric(returned)
                        and abs(volume - round(volume, decimals)) <= 1e-10
                        and abs(volume - 100 * (returned - source) / source)
                        <= 0.5 * 10 ** -decimals + 1e-10)
    else:
        valid_volume = False
    metrics = (numeric(display.get("surface_p95_percent")) and display["surface_p95_percent"] >= 0
               and numeric(display.get("area_change_percent")))
    result["display_status"] = "consistent_with_screen" if valid_volume and metrics else "review_required"
    return result


def review(job, display=None, asset_root=ROOT / "artifacts/beta"):
    return evaluate(pair(job, asset_root), display)


def controls(asset_root=ROOT / "artifacts/beta"):
    results = {}
    for job in PAIRS:
        evidence = pair(job, asset_root)
        display = dict(job=job, **{k + "_sha256": evidence["meshes"][k]["sha256"]
                                   for k in ("source", "returned")},
                       surface_p95_percent=.01, area_change_percent=.01,
                       volume_change_percent=None, volume_unavailable_reason="open surface")
        valid = dict(display)
        if evidence["expected_volume"] == "numeric":
            a, b = (evidence["meshes"][k]["volume_cm3"] for k in ("source", "returned"))
            valid.update(volume_change_percent=round(100*(b-a)/a, 6),
                         volume_change_decimals=6, volume_unavailable_reason=None)
        invalid = dict(valid, volume_change_percent=1. if job == 388 else None,
                       volume_unavailable_reason=None)
        results[str(job)] = dict(evidence=evidence, synthetic_consistent=evaluate(evidence, valid)["display_status"],
                                 synthetic_inconsistent=evaluate(evidence, invalid)["display_status"])
    return dict(schema="daedalus.beta_volume_controls.v1", synthetic_displays=True, jobs=results,
                service_fix_verified=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job", type=int, choices=tuple(PAIRS), nargs="?")
    p.add_argument("--controls", action="store_true")
    p.add_argument("--asset-root", type=Path, default=ROOT / "artifacts/beta", help="Authorized local archive root")
    p.add_argument("--display", type=Path, help="Private manual display transcription")
    args = p.parse_args()
    if args.controls == (args.job is not None) or (args.controls and args.display):
        p.error("Provide a job or --controls")
    result = controls(args.asset_root) if args.controls else review(
        args.job, json.loads(args.display.read_bytes()) if args.display else None, args.asset_root)
    print(json.dumps(result, indent=2, allow_nan=False))
