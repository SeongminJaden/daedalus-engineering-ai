"""Complete the registered riser experiment and summarize paired upper-to-nominal differences."""
import json

from .embodiment_transfer_closed_loop_extension import extend, runner, validate
from .embodiment_transfer_closed_loop_v5 import compare
from .embodiment_transfer_closed_loop_v8 import summarize

PARENT_SHA = "1a76e6812b5b69bc7c848962338aa860a261d597e4ad46e277195d8f06bcc6ce"


def study():
    result = summarize(compare(extend(12, PARENT_SHA), phase=.5, assignment="torque_only", upper=True), upper=True)
    manifest, protocol = runner.cmds.qualification.assets()
    validate(manifest, protocol, result, len(protocol["evaluation_cells_per_target"]))
    if any(row["status"] == "unexecuted" for row in result["roster"]):
        raise ValueError("Final roster contains unassessed assignments")
    return result


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
