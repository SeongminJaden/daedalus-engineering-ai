"""Run the registered 5.94 mm torque-only zero-origin pair with the frozen 5.92 mm reading."""
import json
from .embodiment_transfer_closed_loop_extension import extend

PARENT_SHA="fd505e3ec885ee17313524067c6b21564c78f77c61a43e07b5d773ff7c9e1f39"


def study():
    return extend(3,PARENT_SHA)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
