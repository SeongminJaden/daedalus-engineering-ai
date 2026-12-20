"""Replay nominal-wall torque-only risers at zero origin and compare equal-bias lower-wall runs."""
import json

from .embodiment_transfer_closed_loop_extension import extend
from .embodiment_transfer_closed_loop_v5 import compare

PARENT_SHA = "6872eb14e81cf8ae9592b5d90a56c1374f3a9a5800da3a2a0c269096a57b8b0d"


def study():
    return compare(extend(7, PARENT_SHA), assignment="torque_only")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
