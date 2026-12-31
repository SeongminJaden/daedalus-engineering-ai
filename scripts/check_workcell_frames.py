"""Compare ID 17 in two registered 1920 x 1080 workcell renders."""
import argparse
import json
from pathlib import Path

import cv2

from core.fiducial import evaluate
from scripts.prepare_fiducial_target import detect


def observation(frame):
    if frame is None or frame.shape != (1080, 1920):
        raise ValueError("Expected a readable 1920 x 1080 grayscale frame")
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    ids, corners = detect(frame, dictionary)
    view = {"ids": ids}
    if len(ids) == 1:
        view["corners_px"] = corners[0].reshape(4, 2).tolist()
    return {"oblique": view}


def compare(source, candidate):
    return evaluate(observation(source), observation(candidate), expected_id=17)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    result = compare(cv2.imread(str(args.source), 0), cv2.imread(str(args.candidate), 0))
    print(json.dumps(dict(opencv=cv2.__version__, **result), indent=2))
