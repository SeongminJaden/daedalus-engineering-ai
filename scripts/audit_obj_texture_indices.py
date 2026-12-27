"""Audit positive OBJ texture references and object-local ranges in a local export."""
import hashlib
import io
import json
import subprocess
import sys

import trimesh

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha


def audit(obj):
    total_uv = sum(line.startswith("vt ") for line in obj.splitlines())
    rows, current, uv_count = [], None, 0
    for line in obj.splitlines():
        if line.startswith("o "):
            current = dict(name=line[2:].strip(), uv_start=uv_count, uv_count=0,
                           textured_corners=0, invalid_corners=0, outside_object_corners=0, refs=[])
            rows.append(current)
        elif line.startswith("vt "):
            uv_count += 1
            if current is not None:
                current["uv_count"] += 1
        elif line.startswith("f "):
            if current is None:
                raise ValueError("Face outside named object")
            for corner in line.split()[1:]:
                fields = corner.split("/")
                if len(fields) < 2 or not fields[1]:
                    continue
                index = int(fields[1])
                if index <= 0:
                    raise ValueError("This audit expects positive texture references")
                current["refs"].append(index)
    for row in rows:
        refs = row.pop("refs")
        row["textured_corners"] = len(refs)
        row["invalid_corners"] = sum(i > total_uv for i in refs)
        lo, hi = row["uv_start"], row["uv_start"] + row["uv_count"]
        row["outside_object_corners"] = sum(not lo < i <= hi for i in refs)
    return dict(total_uv=total_uv, textured_objects=[r for r in rows if r["textured_corners"]])


def worker():
    blob = build()
    if sha(blob) != SOURCE_SHA:
        raise ValueError("Changed source")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    obj, _ = trimesh.exchange.obj.export_obj(scene, include_normals=False, include_color=False,
        include_texture=True, return_texture=True, write_texture=False, digits=8, header=None)
    return dict(schema="daedalus.obj_texture_index_audit.v1", source_sha256=SOURCE_SHA,
                obj_sha256=hashlib.sha256(obj.encode()).hexdigest(), audit=audit(obj),
                scope="Local exporter output. Positive indices are checked against the complete OBJ "
                      "texture table. Object-local ranges are diagnostic because OBJ permits shared "
                      "texture coordinates. No service output was evaluated.")


if __name__ == "__main__":
    if "--worker" in sys.argv:
        result = worker()
    else:
        proc = subprocess.run([sys.executable, "-m", __spec__.name, "--worker"],
                              capture_output=True, text=True, check=True, timeout=120)
        result = json.loads(proc.stdout)
    print(json.dumps(result, indent=2))
