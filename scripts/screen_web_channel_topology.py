"""Check local mesh connectivity after coordinated workcell placement changes."""
import copy
import json

from scripts import audit_workcell_topology as topology
from scripts import screen_web_workcell_channel_spacing as spacing
from scripts.prepare_animated_slide import encode, parse

PIN = "pin-01-0"


def open_pin(blob):
    doc, binary = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == PIN]
    mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
    primitive, = mesh["primitives"]
    if primitive.get("mode", 4) != 4:
        raise ValueError("Expected indexed triangles")
    accessor = dict(doc["accessors"][primitive["indices"]])
    if accessor["count"] < 6 or accessor["count"] % 3:
        raise ValueError("Expected complete triangles")
    accessor["count"] -= 3
    accessor.pop("min", None)
    accessor.pop("max", None)
    # Index buffers and meshes may be shared by many instances.
    primitive["indices"] = len(doc["accessors"])
    doc["accessors"].append(accessor)
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append(mesh)
    return encode(doc, binary)


def differences(a, b):
    if a.keys() != b.keys():
        raise ValueError("Node inventory changed")
    keys = ("triangles", "welded_used_vertices", "components", "boundary_edges",
            "nonmanifold_edges", "degenerate_triangles")
    return {name: dict(source=a[name], supplied=b[name],
                       changed_fields=[k for k in keys if a[name][k] != b[name][k]])
            for name in a if any(a[name][k] != b[name][k] for k in keys)}


def audit():
    source, _ = spacing.build()
    supplied = spacing.variant(source)
    damaged = open_pin(supplied)
    a, b, c = (topology.inspect(blob) for blob in (source, supplied, damaged))
    return dict(schema="daedalus.web_channel_topology.v1",
                source_sha256=spacing.digest(source), supplied_sha256=spacing.digest(supplied),
                control_sha256=spacing.digest(damaged), weld_grid_m=topology.WELD_M,
                node_count=len(a), placement_changes=differences(a, b),
                open_pin_changes=differences(b, c),
                scope="Per-node local welded mesh connectivity. Placement and animation do not "
                      "establish physical attachment or continuous clearance. The missing-triangle "
                      "control is synthetic and has no WEB output.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
