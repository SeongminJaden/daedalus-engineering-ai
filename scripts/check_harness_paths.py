"""Run beside harness-paths-001.glb and its exported ZIP with Python 3.8+."""
import json, math, struct, zipfile
from pathlib import Path

raw = Path("harness-paths-001.glb").read_bytes()
size, = struct.unpack_from("<I", raw, 12)
doc = json.loads(raw[20:20+size])
data = raw[28+size:]

def read(index, fmt):
    a = doc["accessors"][index]
    v = doc["bufferViews"][a["bufferView"]]
    offset = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    return list(struct.iter_unpack(fmt, data[offset:offset+v["byteLength"]]))

def measure(label, points):
    mm = [tuple(round(x*1000, 4) for x in p) for p in points]
    if len(mm) != 6:
        raise ValueError("Expected six points per cable")
    length = sum(math.dist(a,b) for a,b in zip(mm, mm[1:]))
    print(label, mm, "mm", round(length,4), "second segment midpoint",
          tuple((x+y)/2 for x,y in zip(mm[1],mm[2])))

    return mm


expected = []
actual = []
for mesh in doc["meshes"]:
    p, = mesh["primitives"]
    if p["mode"] == 3:
        xyz = read(p["attributes"]["POSITION"], "<fff")
        if "indices" in p:
            xyz = [xyz[i] for i, in read(p["indices"], "<H")]
        expected.append(measure("GLB "+mesh["name"], xyz))

with zipfile.ZipFile("harness-paths-001.zip") as archive:
    name, = [n for n in archive.namelist() if n.endswith(".obj")]
    vertices = []
    obj = "unnamed"
    for line in archive.read(name).decode().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "v":
            vertices.append(tuple(map(float, fields[1:4])))
        if fields[0] == "o":
            obj = fields[1]
        if fields[0] == "l":
            indices = [int(i.split("/")[0]) for i in fields[1:]]
            if 0 in indices:
                raise ValueError("OBJ index zero is invalid")
            points = [vertices[i-1 if i > 0 else i] for i in indices]
            actual.append(measure("OBJ "+obj, points))

# Allow object renaming and record reordering, preserving traversal within each line.
if len(expected) != 2 or sorted(actual) != sorted(expected):
    raise SystemExit("Expected one matching ordered cable on each of the two planes")
