"""Prepare a synthetic rotating-spool control for a future single WEB review."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
import trimesh

from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build as source_build, SPOOL, sha
from scripts.prepare_web_textured_bank import accessor
from scripts.prepare_workcell_label_roll import CENTER
from scripts.prepare_workcell_label_roll_motion import TIMES
from scripts.project_complex_workcell_motion import project
from scripts.screen_workcell_label_roll_camera import VIEWS

PIVOT = CENTER + [0., .865, 0.]
ANGLE_DEG = 90.


def build():
    source = source_build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed source")
    doc, raw = parse(source)
    clip, = doc["animations"]
    index, = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == SPOOL]
    node = doc["nodes"][index]
    roots = doc["scenes"][doc.get("scene",0)]["nodes"]
    if (index not in roots or any(index in n.get("children",[]) for n in doc["nodes"])
            or any(k in node for k in ("matrix","translation","rotation","scale","children"))
            or len([c for c in clip["channels"] if c["target"] == dict(node=index,path="translation")]) != 1):
        raise ValueError("Expected one identity root with a translation track")
    mesh = node.pop("mesh")
    node["name"] = SPOOL + "-motion"
    pivot = len(doc["nodes"])
    child = pivot + 1
    node["children"] = [pivot]
    doc["nodes"].extend([dict(name=SPOOL+"-pivot", translation=PIVOT.tolist(), children=[child]),
                         dict(name=SPOOL, mesh=mesh, translation=(-PIVOT).tolist())])
    angles = np.deg2rad(np.linspace(0., ANGLE_DEG, len(TIMES)))
    quats = Rotation.from_rotvec(np.column_stack((np.zeros_like(angles), angles, np.zeros_like(angles)))).as_quat().astype("<f4")
    raw += bytes(-len(raw) % 4)
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=quats.nbytes))
    output = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(quats), type="VEC4"))
    time_inputs = {s["input"] for s in clip["samplers"]}
    if len(time_inputs) != 1:
        raise ValueError("Expected shared source clock")
    clip["channels"].append(dict(sampler=len(clip["samplers"]), target=dict(node=pivot,path="rotation")))
    clip["samplers"].append(dict(input=time_inputs.pop(),output=output,interpolation="LINEAR"))
    clip["name"] = "label-roll-insertion-with-rotation"
    raw += quats.tobytes()
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc,raw)


def report(blob):
    source = source_build()
    original, source_data = parse(source)
    doc, data = parse(blob)
    if any(doc[k] != original[k] for k in ("meshes","materials","textures","images","scenes")):
        raise ValueError("Changed source geometry or material")
    if not data.startswith(source_data):
        raise ValueError("Changed source binary")
    clip, = doc["animations"]
    old_clip, = original["animations"]
    if (clip["channels"][:-1] != old_clip["channels"] or
            clip["samplers"][:-1] != old_clip["samplers"]):
        raise ValueError("Changed original animation")
    original_index, = [i for i,n in enumerate(original["nodes"]) if n.get("name")==SPOOL]
    motion = doc["nodes"][original_index]
    if (motion.get("name") != SPOOL+"-motion" or len(motion.get("children",[])) != 1
            or original_index not in doc["scenes"][doc.get("scene",0)]["nodes"]):
        raise ValueError("Changed motion root")
    channel = clip["channels"][-1]
    if channel["target"]["path"] != "rotation":
        raise ValueError("Missing rotation")
    sampler = clip["samplers"][channel["sampler"]]
    if sampler["interpolation"] != "LINEAR":
        raise ValueError("Changed interpolation")
    quats = accessor(doc,data,sampler["output"],5126,"VEC4",4,"<f4")
    times = accessor(doc,data,sampler["input"],5126,"SCALAR",1,"<f4").ravel()
    if not np.array_equal(times, TIMES) or not np.allclose(np.linalg.norm(quats,axis=1),1,atol=1e-6):
        raise ValueError("Changed rotation clock")
    if channel["target"]["node"] != motion["children"][0]:
        raise ValueError("Rotation targets a different node")
    angles = np.deg2rad(np.linspace(0., ANGLE_DEG, len(times)))
    expected = Rotation.from_rotvec(np.column_stack((np.zeros_like(angles), angles, np.zeros_like(angles))))
    if not np.allclose(Rotation.from_quat(quats).as_matrix(), expected.as_matrix(), atol=1e-6, rtol=0):
        raise ValueError("Changed angular trajectory")
    pivot = doc["nodes"][channel["target"]["node"]]
    child = doc["nodes"][pivot["children"][0]]
    if child["name"] != SPOOL or not np.allclose(np.array(pivot["translation"])+child["translation"],0):
        raise ValueError("Changed pivot")
    if child.get("mesh") != original["nodes"][original_index].get("mesh"):
        raise ValueError("Changed spool mesh")
    candidate_scene = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False)
    transform, _ = candidate_scene.graph.get(SPOOL)
    if not np.allclose(transform, np.eye(4), atol=1e-12, rtol=0):
        raise ValueError("Changed rest transform")
    source_scene = trimesh.load_scene(io.BytesIO(source),file_type="glb",process=False)
    mesh = source_scene.geometry[SPOOL]
    vertex = np.asarray(mesh.vertices)[np.argmax(np.linalg.norm((mesh.vertices-PIVOT)[:,[0,2]],axis=1))]
    relative = vertex-PIVOT
    rotations = Rotation.from_quat(quats)
    moved = rotations.apply(np.broadcast_to(relative,(len(times),3))) + PIVOT
    # The unchanged source translation is along Y, so it commutes with this rotation.
    root = next(n for n in original["nodes"] if n.get("name")==SPOOL)
    root_index = original["nodes"].index(root)
    src_clip, = original["animations"]
    src_channel, = [c for c in src_clip["channels"] if c["target"]==dict(node=root_index,path="translation")]
    src_sampler = src_clip["samplers"][src_channel["sampler"]]
    _, source_data = parse(source)
    translation = accessor(original,source_data,src_sampler["output"],5126,"VEC3",3,"<f4")
    if len(translation)!=len(times) or np.any(translation[:,[0,2]]!=0):
        raise ValueError("Changed spool translation")
    actual = moved + translation
    baseline = vertex + translation
    cameras = {}
    for name, eye in VIEWS.items():
        a,_ = project(baseline,eye,CENTER+[0,.865,0],[0,0,-1])
        b,_ = project(actual,eye,CENTER+[0,.865,0],[0,0,-1])
        cameras[name] = np.linalg.norm(a-b,axis=1).tolist()
    history = web_sources()
    archive = archived_scene_matches(blob,history)
    digest = sha(blob)
    return dict(schema="daedalus.label_roll_rotation_candidate.v1", source_sha256=SOURCE_SHA,
                candidate_sha256=digest, bytes=len(blob), times_s=times.tolist(),
                rotation_axis=[0,1,0], pivot_m=PIVOT.tolist(), angle_deg=ANGLE_DEG,
                source_vertex_m=vertex.tolist(), final_vertex_displacement_m=float(np.linalg.norm(actual[-1]-baseline[-1])),
                projected_vertex_shift_px=cameras, archived_exact_matches=sorted(k for k,v in history.items() if v==digest),
                archived_scene_check=archive, indexed_jobs=len(history), live_job_list_verified=False,
                scope="Synthetic rotating spool with unchanged mesh and texture. One vertex projection "
                      "is not visibility or detector evidence. No service run, contact or dynamics.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,help="Write one new local GLB without overwriting")
    args = parser.parse_args()
    blob = build()
    result = report(blob)
    if args.output:
        with args.output.open("xb") as f:
            f.write(blob)
    print(json.dumps(result,indent=2,allow_nan=False))
