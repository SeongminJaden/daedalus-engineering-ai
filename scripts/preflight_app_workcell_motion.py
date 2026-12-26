"""Screen the pinned animated workcell for a future, separately authorized APP run."""
import hashlib
import json

from scripts.audit_web_motion_contract import inspect as channel_contract
from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.estimate_app_input_payload import COMPONENT_BYTES, WIDTH, inspect
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import build

MOTION_SHA = "a5b37892c60d847442b121ba7822c3db0d16162dbe26457aafc39075c2d31fa0"
STATIC_SHA = "e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032"


def animation_bytes(doc):
    """Count unique animation accessors not already referenced by mesh primitives."""
    mesh_accessors = set()
    for mesh in doc.get("meshes", []):
        for primitive in mesh["primitives"]:
            mesh_accessors.update(primitive["attributes"].values())
            if "indices" in primitive:
                mesh_accessors.add(primitive["indices"])
            for target in primitive.get("targets", []):
                mesh_accessors.update(target.values())
    animated = set()
    for clip in doc.get("animations", []):
        for sampler in clip["samplers"]:
            animated.update((sampler["input"], sampler["output"]))
    extra = animated - mesh_accessors
    total = 0
    for index in extra:
        a = doc["accessors"][index]
        if a["count"] <= 0 or "sparse" in a:
            raise ValueError("Unsupported animation accessor")
        total += a["count"] * COMPONENT_BYTES[a["componentType"]] * WIDTH[a["type"]]
    return dict(unique_animation_accessors=len(animated), additional_accessor_bytes=total)


def measure(blob, expected_sha):
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected_sha:
        raise ValueError("Changed workcell input")
    doc, _ = parse(blob)
    case = dict(file="local-workcell.glb", sha256=digest, bytes=len(blob), triangles=499146)
    measured = inspect(case, blob, include_limits=True)
    return dict(sha256=digest, glb_bytes=len(blob), payload=measured,
                animation=animation_bytes(doc))


def audit():
    motion, static = build()
    a, ab = parse(motion)
    s, sb = parse(static)
    if any(a.get(k) != s.get(k) for k in ("nodes", "meshes", "scenes", "materials")) or ab[:len(sb)] != sb:
        raise ValueError("Animation changed static geometry")
    channels = channel_contract(motion)
    if channels["status"] != "within_contract" or s.get("animations"):
        raise ValueError("Unexpected animation contract")
    history = web_sources()
    return dict(schema="daedalus.app_workcell_motion_preflight.v1",
                motion=measure(motion, MOTION_SHA), static=measure(static, STATIC_SHA),
                channel_contract=channels, static_geometry_preserved=True,
                archived_scene_check=archived_scene_matches(motion, history),
                host_approval_verified=False, device_eligibility_verified=False, billing_verified=False,
                spending_authorized=False, app_run=False,
                scope="Local synthetic input inspection. Packed animation bytes are additional to the "
                      "hypothetical mesh/texture payload. Runtime VRAM, cloud cost and APP eligibility are unknown.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
