"""Extract one static identity-root bushing from an authored workcell GLB."""
import copy

import numpy as np

from scripts import study_workcell_packed_material as material


def isolate(blob, name):
    """Copy referenced buffer views without changing vertex, UV or image bytes."""
    doc, binary = material.parse(blob)
    if name not in material.texture.bank.NAMES[:12]:
        raise ValueError("Expected a registered bushing name")
    material.binding(doc, binary, name)  # validates the identity-root leaf and supported layout
    node_index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == name]
    if any(c.get("target", {}).get("node") == node_index for a in doc.get("animations", [])
           for c in a["channels"]):
        raise ValueError("Animated bushing cannot be isolated as a static leaf")
    node = copy.deepcopy(doc["nodes"][node_index])
    mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
    prim, = mesh["primitives"]
    mat = copy.deepcopy(doc["materials"][prim["material"]])
    pbr = mat["pbrMetallicRoughness"]
    # This restricted extractor supports only the authored packed material layout.
    if (set(mat) - {"name", "pbrMetallicRoughness", "occlusionTexture"}
            or set(pbr) - {"metallicRoughnessTexture", "metallicFactor", "roughnessFactor"}
            or set(prim) - {"attributes", "indices", "mode", "material"}
            or set(node) - {"name", "mesh"} or set(mesh) - {"name", "extras", "primitives"}):
        raise ValueError("Unsupported bushing material or mesh extensions")
    out = dict(asset=copy.deepcopy(doc["asset"]), scene=0, scenes=[dict(nodes=[0])],
               nodes=[node], meshes=[mesh], materials=[mat], accessors=[], bufferViews=[],
               textures=[], images=[], samplers=[], buffers=[dict(byteLength=0)])
    raw = bytearray()
    views, accessors, textures, images, samplers = {}, {}, {}, {}, {}

    def view(i):
        if i in views:
            return views[i]
        v = copy.deepcopy(doc["bufferViews"][i])
        if v.get("buffer") != 0 or "extensions" in v:
            raise ValueError("Unsupported buffer view")
        start, size = v.get("byteOffset", 0), v["byteLength"]
        if start < 0 or size < 0 or start + size > len(binary):
            raise ValueError("Invalid buffer view range")
        raw.extend(b"\0" * (-len(raw) % 4))
        v.update(buffer=0, byteOffset=len(raw))
        raw.extend(binary[start:start+size])
        views[i] = len(out["bufferViews"])
        out["bufferViews"].append(v)
        return views[i]

    def accessor(i):
        if i not in accessors:
            a = copy.deepcopy(doc["accessors"][i])
            if "sparse" in a or "extensions" in a:
                raise ValueError("Unsupported accessor")
            a["bufferView"] = view(a["bufferView"])
            accessors[i] = len(out["accessors"])
            out["accessors"].append(a)
        return accessors[i]

    def tex(i):
        if i not in textures:
            t = copy.deepcopy(doc["textures"][i])
            if set(t) - {"source", "sampler", "name"}:
                raise ValueError("Unsupported texture extension")
            im = t["source"]
            if im not in images:
                image = copy.deepcopy(doc["images"][im])
                if set(image) - {"bufferView", "mimeType", "name"}:
                    raise ValueError("External or extended image")
                image["bufferView"] = view(image["bufferView"])
                images[im] = len(out["images"])
                out["images"].append(image)
            t["source"] = images[im]
            sm = t["sampler"]
            if sm not in samplers:
                sampler = copy.deepcopy(doc["samplers"][sm])
                if set(sampler) - {"name", "magFilter", "minFilter", "wrapS", "wrapT"}:
                    raise ValueError("Unsupported sampler")
                samplers[sm] = len(out["samplers"])
                out["samplers"].append(sampler)
            t["sampler"] = samplers[sm]
            textures[i] = len(out["textures"])
            out["textures"].append(t)
        return textures[i]

    node["mesh"] = prim["material"] = 0
    prim["attributes"] = {k: accessor(v) for k, v in prim["attributes"].items()}
    prim["indices"] = accessor(prim["indices"])
    for info in (pbr.get("metallicRoughnessTexture"), mat.get("occlusionTexture")):
        if info is not None:
            if set(info) - {"index", "texCoord", "strength"}:
                raise ValueError("Unsupported texture binding")
            info["index"] = tex(info["index"])
    out["buffers"][0]["byteLength"] = len(raw)
    result = material.encode(out, bytes(raw))
    before = material.binding(doc, binary, name)
    after_doc, after_bin = material.parse(result)
    after = material.binding(after_doc, after_bin, name)
    for a, b in zip(before, after, strict=True):
        if not np.array_equal(a, b):
            raise ValueError("Extracted binding differs from original")
    return result
