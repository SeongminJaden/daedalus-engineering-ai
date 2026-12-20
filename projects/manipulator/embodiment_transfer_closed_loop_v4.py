"""Complete the lower-wall riser trials with torque-only geometry and half-bin velocity origin."""
import json

from .embodiment_transfer_closed_loop_extension import extend

PARENT_SHA = "3cddad6a89295612446e22c64203261b7452459b016612d59223170ad0c82636"


def study():
    return extend(4, PARENT_SHA)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
