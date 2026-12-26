"""Local GLB inventory. Counts declared data, not GPU work or service charges."""
from scripts.prepare_animated_slide import parse


def inventory(blob):
    doc, _ = parse(blob)
    accessors = doc.get("accessors", [])
    meshes = doc.get("meshes", [])
    nodes = doc.get("nodes", [])
    triangles = []
    for mesh in meshes:
        count = 0
        for primitive in mesh["primitives"]:
            if primitive.get("mode", 4) != 4:
                raise ValueError("Only triangle primitives are supported")
            accessor = primitive.get("indices", primitive["attributes"]["POSITION"])
            n = accessors[accessor]["count"]
            if n % 3:
                raise ValueError("Incomplete triangle primitive")
            count += n // 3
        triangles.append(count)
    instances = []
    for node in nodes:
        if "EXT_mesh_gpu_instancing" in node.get("extensions", {}):
            raise ValueError("GPU instancing is outside the inventory scope")
        if "mesh" in node:
            instances.append(triangles[node["mesh"]])
    return dict(file_bytes=len(blob), declared_meshes=len(meshes),
                mesh_nodes=len(instances), unique_mesh_triangles=sum(triangles),
                declared_node_triangles=sum(instances),
                animation_channels=sum(len(a["channels"]) for a in doc.get("animations", [])))


def compare(reference, supplied):
    a, b = inventory(reference), inventory(supplied)
    return dict(reference=a, supplied=b,
                byte_ratio=b["file_bytes"] / a["file_bytes"],
                node_triangle_ratio=(b["declared_node_triangles"] / a["declared_node_triangles"]
                                     if a["declared_node_triangles"] else None),
                service_gpu_seconds=None, service_credits=None,
                scope="All declared meshes and mesh nodes, including unreferenced nodes. "
                      "No scene traversal, GPU timing, or service billing inference.")
