"""Compare base-color samples on the pinned planar tag in local coordinates."""
import json
import struct

import numpy as np

from scripts import review_gate_label_texture as texture
from scripts import review_workcell_gate_return as gate
from scripts.prepare_animated_slide import parse, encode

GRID = 64
PLANE_TOL_M = 1e-6


def geometry(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local limit")
    doc, binary = parse(blob)
    if doc.get("extensionsRequired") or len(doc.get("buffers", [])) != 1 or "uri" in doc["buffers"][0]:
        raise ValueError("Unsupported resources")
    index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == texture.NODE]
    node = doc["nodes"][index]
    if (index not in doc["scenes"][doc.get("scene", 0)]["nodes"]
            or any(index in n.get("children", []) for n in doc["nodes"])
            or any(k in node for k in ("matrix", "translation", "rotation", "scale", "skin", "weights"))):
        raise ValueError("Expected an untransformed tag root")
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if primitive.get("mode", 4) != 4 or primitive.get("extensions"):
        raise ValueError("Unsupported tag primitive")
    if any(c.get("target", {}).get("node") == index for clip in doc.get("animations", [])
           for c in clip.get("channels", [])):
        raise ValueError("Animated tag is unsupported")
    material = doc["materials"][primitive["material"]]
    binding = material["pbrMetallicRoughness"]["baseColorTexture"]
    tex = doc["textures"][binding["index"]]
    sampler = doc["samplers"][tex["sampler"]] if "sampler" in tex else {}
    if (sampler.get("wrapS", 10497) != 10497 or sampler.get("wrapT", 10497) != 10497
            or sampler.get("magFilter", 9729) != 9729 or sampler.get("extensions")):
        raise ValueError("Unsupported tag sampler")

    def read(index, kind, types, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        if (a["type"] != kind or a["componentType"] not in types or a.get("normalized")
                or "sparse" in a or view["buffer"] != 0 or not 0 < a["count"] <= 24576):
            raise ValueError("Unsupported tag accessor")
        dtype = np.dtype(types[a["componentType"]])
        size = dtype.itemsize * width
        offset = a.get("byteOffset", 0)
        stride = view.get("byteStride", size)
        start = view.get("byteOffset", 0)
        if (min(offset, start) < 0 or stride < size or start + view["byteLength"] > len(binary)
                or offset+(a["count"]-1)*stride+size > view["byteLength"]):
            raise ValueError("Accessor outside tag buffer")
        values = np.ndarray((a["count"], width), dtype=dtype, buffer=binary,
                            offset=start+offset, strides=(stride, dtype.itemsize))
        if not np.isfinite(values).all():
            raise ValueError("Nonfinite tag accessor")
        return values

    xyz = read(primitive["attributes"]["POSITION"], "VEC3", {5126: "<f4"}, 3).astype(float)
    uv = read(primitive["attributes"]["TEXCOORD_0"], "VEC2", {5126: "<f4"}, 2).astype(float)
    indices = read(primitive["indices"], "SCALAR", {5123: "<u2", 5125: "<u4"}, 1).ravel()
    if len(xyz) != len(uv) or len(xyz) > 4096 or len(indices)%3 or len(indices) > 24576 or indices.max() >= len(xyz):
        raise ValueError("Invalid tag triangles")
    pixels, _, material = texture.extract(blob)
    return xyz, uv, indices.reshape(-1,3), pixels, material


def sample(mesh, points):
    xyz, uv, faces, pixels, _ = mesh
    if np.max(np.abs(xyz[:,1]-points[0,1])) > PLANE_TOL_M:
        raise ValueError("Tag plane changed")
    mapped = np.full((len(points), 2), np.nan)
    xy = points[:, [0,2]]
    for face in faces:
        tri = xyz[face][:, [0,2]]
        matrix = np.column_stack((tri[1]-tri[0], tri[2]-tri[0]))
        if abs(np.linalg.det(matrix)) < 1e-14:
            raise ValueError("Degenerate tag triangle")
        bary = (xy-tri[0]) @ np.linalg.inv(matrix).T
        weights = np.column_stack((1-bary.sum(axis=1), bary))
        inside = np.all(weights >= -1e-8, axis=1)
        if not inside.any():
            continue
        values = weights[inside] @ uv[face]
        prior = mapped[inside]
        both = np.isfinite(prior).all(axis=1)
        if both.any() and not np.allclose(prior[both], values[both], atol=1e-6, rtol=0):
            raise ValueError("Ambiguous tag UV mapping")
        mapped[inside] = values
    covered = np.isfinite(mapped).all(axis=1)
    colors = np.zeros((len(points), 3))
    # glTF default repeat and a bilinear sample at texel centers, in encoded RGB.
    coords = mapped[covered] * [pixels.shape[1], pixels.shape[0]] - .5
    base = np.floor(coords).astype(int)
    frac = coords-base
    for dx, dy in ((0,0),(1,0),(0,1),(1,1)):
        weight = (frac[:,0] if dx else 1-frac[:,0]) * (frac[:,1] if dy else 1-frac[:,1])
        colors[covered] += weight[:,None]*pixels[(base[:,1]+dy)%pixels.shape[0], (base[:,0]+dx)%pixels.shape[1]]
    return covered, colors


def measure(candidate):
    source = gate.source_blob()
    result = dict(schema="daedalus.gate_tag_surface.v1", source_sha256=gate.sha(source),
                  output_sha256=gate.sha(candidate), grid=GRID)
    try:
        ref, actual = geometry(source), geometry(candidate)
        xyz = ref[0]
        lo, hi = xyz.min(axis=0), xyz.max(axis=0)
        u, v = np.meshgrid((np.arange(GRID)+.5)/GRID, (np.arange(GRID)+.37)/GRID)
        points = np.column_stack((lo[0]+u.ravel()*(hi[0]-lo[0]), np.full(GRID**2, xyz[0,1]),
                                  lo[2]+v.ravel()*(hi[2]-lo[2])))
        a, ca = sample(ref, points)
        b, cb = sample(actual, points)
        if not a.all():
            raise ValueError("Incomplete reference coverage")
        diff = np.abs(ca-cb).mean(axis=1).reshape(GRID, GRID)
        patches = [float(diff[y:y+16,x:x+16].mean()) for y in range(0,GRID,16) for x in range(0,GRID,16)]
        material_same = ref[4] == actual[4]
        result.update(status="measured", missing_samples=int((~b).sum()), mean_rgb_error=float(diff.mean()),
                      max_patch_mae=max(patches), material_unchanged=material_same,
                      passes=bool(b.all() and material_same and max(patches) <= texture.PATCH_MAE_LIMIT),
                      scope="Planar tag coverage and encoded RGB bilinear samples. No lighting or rendered visibility.")
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error) as exc:
        result.update(status="unresolved", passes=False, reason=str(exc))
    return result


def subdivided_control():
    source = gate.source_blob()
    doc, binary = parse(source)
    xyz, uv, faces, _, _ = geometry(source)
    centers = xyz[faces].mean(axis=1)
    center_uv = uv[faces].mean(axis=1)
    n = len(xyz)
    vertices = np.vstack((xyz, centers)).astype("<f4")
    coords = np.vstack((uv, center_uv)).astype("<f4")
    triangles = np.array([(int(a),int(b),n+i) for i, f in enumerate(faces)
                          for a,b in zip(f, np.roll(f,-1))], dtype="<u4")
    data = bytearray(binary)
    def append(array, kind, component):
        data.extend(bytes(-len(data)%4))
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes))
        data.extend(array.tobytes())
        index = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=component, count=len(array), type=kind))
        return index
    node, = [n for n in doc["nodes"] if n.get("name") == texture.NODE]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    primitive["attributes"]["POSITION"] = append(vertices, "VEC3", 5126)
    primitive["attributes"]["TEXCOORD_0"] = append(coords, "VEC2", 5126)
    primitive["indices"] = append(triangles.reshape(-1), "SCALAR", 5125)
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, bytes(data))


def controls():
    return dict(schema="daedalus.gate_tag_surface_controls.v1", synthetic=True,
                identity=measure(gate.source_blob()), subdivided=measure(subdivided_control()),
                blank=measure(texture.blank_control()), shifted_uv=measure(texture.shifted_uv_control()))


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
