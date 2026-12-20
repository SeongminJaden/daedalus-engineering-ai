"""Evaluate the first upper-wall pair and compare with matched nominal-wall zero-phase trials."""
import json

from .embodiment_transfer_closed_loop_extension import extend
from .embodiment_transfer_closed_loop_v5 import compare

PARENT_SHA = "73f8d459070933e87a5710ba86fb7caef6305c4021c02d909f5b9c7fe8048ccc"


def study():
    return compare(extend(9, PARENT_SHA), upper=True)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
