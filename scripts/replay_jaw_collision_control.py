"""Measure instantaneous MuJoCo contacts in the job 409 collision control."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import mujoco


def replay(path):
    xml = path.read_bytes()
    results = {}
    for width in (29, 32):
        root = ET.fromstring(xml)
        geom = root.find(".//geom[@name='gauge_face']")
        geom.set("size", f"{width / 2000} .004 .0005")
        model = mujoco.MjModel.from_xml_string(ET.tostring(root, encoding="unicode"))
        data = mujoco.MjData(model)
        at = {}
        for z in (-1, 25.72, 29.99, 30.01, 35, 39.9, 42):
            data.qpos[0] = z / 1000
            mujoco.mj_forward(model, data)
            pads = set()
            for contact in data.contact:
                names = {model.geom(i).name for i in contact.geom}
                if "gauge_face" in names:
                    pads.update(names - {"gauge_face"})
            at[str(z)] = sorted(pads)
        results[str(width)] = at
    return dict(job=409, engine="MuJoCo", version=mujoco.__version__,
                model_sha256=hashlib.sha256(xml).hexdigest(), contacts_by_width_mm_and_front_z_mm=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    print(json.dumps(replay(parser.parse_args().model), indent=2))
