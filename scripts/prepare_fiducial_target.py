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


def detect(image, dictionary):
    detector = cv2.aruco.ArucoDetector(dictionary)
    corners, ids, _ = detector.detectMarkers(np.ascontiguousarray(image))
    return ([] if ids is None else ids.flatten().tolist()), corners


def detected_ids(image, dictionary):
    return detect(image, dictionary)[0]


def score_views(directory, dictionary):
    results = {}
    for width in (128, 64, 48, 32, 24, 16):
        with Image.open(directory / f"tag-{width}.png") as frame:
            if frame.size != (256, 256):
                raise ValueError(f"Unexpected camera resolution for tag-{width}.png")
            pixels = np.asarray(frame.convert("L"))
        ids, corners = detect(pixels, dictionary)
        results[width] = dict(ids=ids, mirrored_ids=detected_ids(np.fliplr(pixels), dictionary))
        if ids == [17]:
            results[width]["corners_px"] = corners[0].reshape(4, 2).tolist()
    return results


def compare_ids(source, observed):
    if source != [17]:
        return "excluded_source"
    if not observed:
        return "missed"
    if len(observed) > 1:
        return "multiple"
    return "retained" if observed == source else "wrong_id"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("output", type=Path, nargs="?")
    mode.add_argument("--views", type=Path, help="Score a render_fiducial.py directory")
    parser.add_argument("--reference", type=Path, help="Source views for paired scoring")
    args = parser.parse_args()
    if args.reference and not args.views:
        parser.error("--reference requires --views")

    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    if args.views:
        results = score_views(args.views, dictionary)
        if args.reference:
            reference = score_views(args.reference, dictionary)
            for width, result in results.items():
                source_ids = reference[width]["ids"]
                result["source_ids"] = source_ids
                result["outcome"] = compare_ids(source_ids, result["ids"])
                if result["outcome"] == "retained":
                    # OpenCV orders the corners relative to the decoded marker orientation.
                    delta = np.asarray(result["corners_px"]) - reference[width]["corners_px"]
                    result["center_shift_px"] = delta.mean(axis=0).tolist()
                    result["corner_rms_px"] = float(np.sqrt(np.mean(np.sum(delta**2, axis=1))))
        print(json.dumps(results, indent=2))
        return 0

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
