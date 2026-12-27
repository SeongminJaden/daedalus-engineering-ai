"""Compare registered texture cues and geometric visibility in a supplied motion GLB."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES, contract
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha, shifted_control
from scripts.prepare_workcell_label_roll import CENTER
from scripts.project_complex_workcell_motion import project
from scripts.review_label_roll_motion_camera import scene_parts, SURFACE_TOL_M
from scripts.review_label_roll_texture_motion import binding, sample
from scripts.screen_label_roll_motion_camera import CAMERAS, TIMES, offsets
from scripts.screen_label_roll_texture_visibility import BACKGROUND, probes


def registered(candidate, points):
    triangles, uv, image = binding(candidate)
    mesh = trimesh.Trimesh(vertices=triangles.reshape(-1, 3),
                           faces=np.arange(len(triangles)*3).reshape(-1, 3), process=False)
    closest, distance, face = trimesh.proximity.closest_point_naive(mesh, points)
    bary = trimesh.triangles.points_to_barycentric(triangles[face], closest)
    valid = (distance <= SURFACE_TOL_M) & np.isfinite(bary).all(axis=1)
    colors = np.zeros((len(points), 3), dtype=int)
    colors[valid] = sample(np.einsum("ij,ijk->ik", bary[valid], uv[face[valid]]), image)
    return closest, colors, valid


def visible(points, shifts, meshes, base_max, eye):
    moved = points + shifts["label-roll-spool"]
    if min(float(moved[:, 0].min()), eye[0]) <= base_max:
        raise ValueError("Base scene can intersect a camera ray")
    pixels, _ = project(moved, eye, CENTER+[0, .865, 0], [0, 0, -1])
    triangles = np.concatenate([meshes[n].triangles+shifts.get(n, np.zeros(3)) for n in sorted(meshes)])
    result = []
    for point, pixel in zip(moved, pixels, strict=True):
        ray = point-np.asarray(eye)
        distance = np.linalg.norm(ray)
        hit = first_hit(triangles, eye, ray/distance)
        if not np.isfinite(hit) or hit > distance+SURFACE_TOL_M:
            result.append(None)
        else:
            result.append(bool(hit >= distance-SURFACE_TOL_M and
                               0 <= pixel[0] < 1280 and 0 <= pixel[1] < 720))
    return result


def loss_witness(index, source_visible, candidate_visible, source_rgb, candidate_rgb):
    """Separate a lost cue's appearance and geometric visibility conditions."""
    if not source_visible or not np.any(source_rgb != BACKGROUND):
        return None
    appearance = not bool(np.any(candidate_rgb != BACKGROUND))
    visibility = not candidate_visible
    if not appearance and not visibility:
        return None
    return dict(probe_id=index, reason="appearance_and_visibility" if appearance and visibility else
                "appearance" if appearance else "visibility", source_rgb=source_rgb.tolist(),
                candidate_rgb=candidate_rgb.tolist(), candidate_visible=bool(candidate_visible))


def compare(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    result = dict(schema="daedalus.label_roll_texture_visibility_return.v1",
                  source_sha256=SOURCE_SHA, candidate_sha256=sha(candidate),
                  service_provenance_verified=False, views={},
                  scope="Registered static texels moved along root translations, with fixed pinhole cameras "
                        "and fixture triangle occlusion. No rendered recognition or physical measurement.")
    if contract(candidate) != "within_contract":
        return dict(result, status="unresolved", reason="changed_channel_contract")
    try:
        points, ref_rgb = probes(source)
        actual_points, rgb, valid = registered(candidate, points)
        sm, sb = scene_parts(source)
        cm, cb = scene_parts(candidate)
        ref_cues = np.any(ref_rgb != BACKGROUND, axis=1)
        cues = np.any(rgb != BACKGROUND, axis=1)
        for name, eye in CAMERAS.items():
            rows = []
            for time in TIMES:
                a = visible(points, offsets(source, time), sm, sb, eye)
                b = visible(actual_points, offsets(candidate, time), cm, cb, eye)
                known = [i for i in range(len(points)) if valid[i] and a[i] is not None and b[i] is not None]
                losses = [w for i in known if (w := loss_witness(i, a[i], b[i], ref_rgb[i], rgb[i])) is not None]
                rows.append(dict(time_s=time, unresolved=len(points)-len(known), losses=losses,
                    source_visible_cues=sum(bool(a[i] and ref_cues[i]) for i in known),
                    candidate_visible_cues=sum(bool(b[i] and cues[i]) for i in known),
                    lost_visible_cues=sum(bool(a[i] and ref_cues[i] and not (b[i] and cues[i])) for i in known),
                    gained_visible_cues=sum(bool(b[i] and cues[i] and not (a[i] and ref_cues[i])) for i in known),
                    changed_rgb=sum(bool(np.any(ref_rgb[i] != rgb[i])) for i in known)))
            result["views"][name] = rows
        return dict(result, status="compared" if valid.all() else "partial")
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc), views={})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls", action="store_true")
    g.add_argument("--candidate", type=Path)
    a = p.parse_args()
    if a.candidate and a.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    if a.controls:
        source = build()
        out = dict(synthetic=True, identity=compare(source), shifted_uv=compare(shifted_control(source)))
    else:
        out = compare(a.candidate.read_bytes())
    print(json.dumps(out, indent=2, allow_nan=False))
