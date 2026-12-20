"""Evaluate nominal-wall matched half-bin risers and compare the paired lower-wall records."""
import json

from .embodiment_transfer_closed_loop_extension import extend
from .embodiment_transfer_closed_loop_v5 import compare

PARENT_SHA = "940d8d06c0080e88e8047ace9973214aa6e621d93ce3e66519a03c242b7acc88"


def study():
    return compare(extend(6, PARENT_SHA), phase=.5)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
