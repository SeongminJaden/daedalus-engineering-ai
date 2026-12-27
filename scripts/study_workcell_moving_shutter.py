"""Build and screen a synthetic moving inspection shutter in a robotic workcell."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh
import io

from scripts import prepare_web_occlusion_workcell as screen
from scripts.audit_web_visibility_return import geometry, at_time, first_hit, nearby
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays
from scripts.prepare_animated_slide import parse, encode

TIMES = (0., .25, .5, .75, 1.)
OFFSETS = (.06, .03, 0., -.03, -.06)


def prepare():
    fixed, omission = screen.prepare()
    doc, binary = parse(fixed)
    node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == screen.SCREEN]
    positions = np.asarray(screen.CENTER) + np.column_stack((OFFSETS, np.zeros((5, 2))))
    doc["nodes"][node]["translation"] = positions[0].tolist()
    data = bytearray(binary)

    def append(values, kind):
        array = np.asarray(values, dtype="<f4")
        data.extend(bytes(-len(data) % 4))
        vi, ai = len(doc["bufferViews"]), len(doc["accessors"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes))
        doc["accessors"].append(dict(bufferView=vi, componentType=5126, count=len(array), type=kind,
                                     min=array.min(axis=0).tolist(), max=array.max(axis=0).tolist()))
        data.extend(array.tobytes())
        return ai

    t = append(np.asarray(TIMES).reshape(-1, 1), "SCALAR")
    xyz = append(positions, "VEC3")
    clip, = doc["animations"]
    sampler = len(clip["samplers"])
    clip["samplers"].append(dict(input=t, output=xyz, interpolation="LINEAR"))
    clip["channels"].append(dict(sampler=sampler, target=dict(node=node, path="translation")))
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, bytes(data)), fixed, omission


def audit():
    moving, fixed, omission = prepare()
    doc, binary = parse(moving)
    clip, = doc["animations"]
    channel, = [c for c in clip["channels"] if doc["nodes"][c["target"]["node"]]["name"] == screen.SCREEN]
    sampler = clip["samplers"][channel["sampler"]]
    def values(index, width):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        if a["componentType"] != 5126 or v.get("byteStride"):
            raise ValueError("Unexpected shutter accessor")
        return np.frombuffer(binary, dtype="<f4", count=a["count"] * width,
                             offset=v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, width)
    t, xyz = values(sampler["input"], 1)[:, 0], values(sampler["output"], 3)
    if not np.array_equal(t, TIMES) or not np.allclose(xyz[2], screen.CENTER, atol=1e-7):
        raise ValueError("Changed shutter protocol")
    mesh = trimesh.load_scene(io.BytesIO(moving), file_type="glb", process=False)
    transform, geom = mesh.graph[screen.SCREEN]
    shutter = trimesh.transform_points(mesh.geometry[geom].vertices, transform) - xyz[0]
    shutter_faces = np.asarray(mesh.geometry[geom].faces)
    local_triangles = shutter[shutter_faces]
    baseline = geometry(omission)
    rows = []
    for time in TIMES:
        static, pins = at_time(baseline, time)
        vertices, target = pins[screen.TARGET]
        other = [tri for name, (_, tri) in pins.items() if name != screen.TARGET]
        all_fixed = np.concatenate([static, *other])
        translation = np.array([np.interp(time, t, xyz[:, i]) for i in range(3)])
        moving_tri = local_triangles + translation
        fixed_tri = local_triangles + np.asarray(screen.CENTER)
        for view in ("original", "elevated"):
            eye = np.asarray(VIEWS[view])
            blockers = nearby(all_fixed, eye, vertices)
            counts = dict(target_miss=0, baseline_visible=0, baseline_occluded=0,
                          moving_occluded=0, fixed_occluded=0, new_occlusion=0)
            for _, ray, in_frame in camera_rays(vertices, eye):
                if not in_frame:
                    counts["target_miss"] += 1
                    continue
                hit = first_hit(target, eye, ray)
                if not np.isfinite(hit):
                    counts["target_miss"] += 1
                    continue
                base_blocked = first_hit(blockers, eye, ray) < hit - 1e-7
                moving_blocked = base_blocked or first_hit(moving_tri, eye, ray) < hit - 1e-7
                fixed_blocked = base_blocked or first_hit(fixed_tri, eye, ray) < hit - 1e-7
                counts["baseline_occluded" if base_blocked else "baseline_visible"] += 1
                counts["moving_occluded"] += int(moving_blocked)
                counts["fixed_occluded"] += int(fixed_blocked)
                counts["new_occlusion"] += int(moving_blocked and not base_blocked)
            rows.append(dict(time_s=time, view=view, **counts))
    return dict(schema="daedalus.moving_shutter.v1", source_sha256=screen.digest(moving),
                fixed_sha256=screen.digest(fixed), omission_sha256=screen.digest(omission),
                target=screen.TARGET, times_s=list(TIMES), rows=rows,
                scope="Synthetic moving shutter and fixed/omitted controls. Sparse source-projected "
                      "rays only; no physical clearance, rendered detection or service result.")


def plan():
    from scripts.beta_input_index import archived_scene_matches, web_sources

    candidate, fixed, omission = prepare()
    history = web_sources()
    return dict(schema="daedalus.moving_shutter_plan.v1",
                source_sha256=screen.digest(candidate), bytes=len(candidate),
                fixed_sha256=screen.digest(fixed), omission_sha256=screen.digest(omission),
                historical_exact_jobs=sorted(j for j, h in history.items() if h == screen.digest(candidate)),
                archived_scene_check=archived_scene_matches(candidate, history),
                live_jobs_verified=False, quote_verified=False, submission_authorized=False,
                required_checks=["live job list and relevant fixes", "quote and balance",
                                 "manual confirmation"],
                scope="Offline input screening only. Historical absence does not establish live novelty.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--plan", action="store_true")
    options.add_argument("--output", type=Path, help="Create one local candidate GLB; never overwrite")
    args = parser.parse_args()
    if args.output:
        with args.output.open("xb") as stream:
            stream.write(prepare()[0])
        print(json.dumps(dict(file=str(args.output), status="created_locally")))
    else:
        print(json.dumps(plan() if args.plan else audit(), indent=2, allow_nan=False))
