"""Evaluate matched upper-wall risers at half-bin origin and compare the nominal-wall controls."""
import json

from .embodiment_transfer_closed_loop_extension import extend
from .embodiment_transfer_closed_loop_v5 import compare

PARENT_SHA = "d6380877ece728c2219b94e90b3fa0809ddf65ee9c5d7f7fcda4771e90708bc7"


def study():
    return compare(extend(10, PARENT_SHA), phase=.5, upper=True)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
