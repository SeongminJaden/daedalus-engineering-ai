# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy==2.2.6", "opencv-python-headless==4.11.0.86", "Pillow==13.0.0", "trimesh==5.2.2"]
# ///
"""Build a 100 mm tag plate and check marker identity in its embedded texture."""
import argparse
import hashlib
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
import trimesh


def detected_ids(image, dictionary):
    detector = cv2.aruco.ArucoDetector(dictionary)
    _, ids, _ = detector.detectMarkers(np.ascontiguousarray(image))
    return [] if ids is None else ids.flatten().tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    image = np.full((160, 160), 255, dtype=np.uint8)
    image[16:144, 16:144] = cv2.aruco.generateImageMarker(dictionary, 17, 128)
    uv = np.array([[0., 0.], [1., 0.], [1., 1.], [0., 1.]])
    mesh = trimesh.Trimesh(vertices=np.column_stack((uv * 0.1, np.zeros(4))),
                           faces=[[0, 1, 2], [0, 2, 3]], process=False)
    material = trimesh.visual.material.PBRMaterial(
        baseColorTexture=Image.fromarray(image).convert("RGB"), doubleSided=True)
    mesh.visual = trimesh.visual.texture.TextureVisuals(uv=uv, material=material)
    blob = mesh.export(file_type="glb")
    args.output.write_bytes(blob)

    saved = trimesh.load(args.output, force="mesh", process=False)
    pixels = np.asarray(saved.visual.material.baseColorTexture.convert("L"))
    blank = np.full_like(pixels, 255)
    result = {str(90 * k): detected_ids(np.rot90(pixels, k), dictionary)
              for k in range(4)}
    blank_ids = detected_ids(blank, dictionary)
    print(json.dumps(dict(sha256=hashlib.sha256(blob).hexdigest(),
                          quarter_turn_ids=result, blank_ids=blank_ids), indent=2))
    return 0 if all(ids == [17] for ids in result.values()) and not blank_ids else 1


if __name__ == "__main__":
    raise SystemExit(main())
