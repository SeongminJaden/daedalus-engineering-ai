"""Replay upper-wall torque-only risers at zero phase and compare with nominal-wall controls."""
import json

from .embodiment_transfer_closed_loop_extension import extend
from .embodiment_transfer_closed_loop_v5 import compare

PARENT_SHA = "33b36f73ae821fa753af46f30f5daa0b26d796eeabac6fcb9220c8783f37198f"


def study():
    return compare(extend(11, PARENT_SHA), assignment="torque_only", upper=True)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
