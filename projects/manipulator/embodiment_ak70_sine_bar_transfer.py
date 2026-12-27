"""Prospective geometry-only sine-bar datum on the encoder-selected AK70 release."""
import json
import math

from . import embodiment_connector_loaded_commission
from . import embodiment_ak70_bellows_transfer as prior

BELLOWS = ("embodiment-ak70-bellows-transfer-v1.json",
           "2068bbbac6971cd579e1440470b71642ed9a4cc12702263f2896d56818abe156")


def fixture():
    low = [410, 140, 45]
    spacing, angle, standoff = 50, 30, 10
    high = [low[0] + spacing * math.cos(math.radians(angle)), low[1],
            low[2] + spacing * math.sin(math.radians(angle))]
    return dict(family="sine bar high pin", frame="robot base", low_pin_mm=low,
                spacing_mm=spacing, inclination_deg=angle, incline_plane="XZ, positive X and Z",
                high_pin_mm=high, vertical_standoff_mm=standoff,
                goal_m=[high[0] / 1000, high[1] / 1000, (high[2] + standoff) / 1000])


def report():
    registry = prior.dataset.development_bundle(prior.dataset.fmt.ROOT)
    receipts = prior.dataset.reconstruct(registry)
    if receipts != prior.enc.io.pinned(prior.DATASET)["decisions"]:
        raise ValueError("Changed development decision")
    trial = prior.execute(receipts, geometry=fixture(), prior_fixtures=(BELLOWS,), explain_admission=True)
    return dict(schema="daedalus.ak70_sine_bar_transfer.v1", experiment=trial,
                choices=[dict(sha256=r["sha256"], choice=r["body"]["choice"],
                              status=trial["status"] if r["body"]["choice"] else "abstained_on_encoder")
                         for r in receipts],
                scope="Single geometry-defined Cartesian point. Both the goal and single-attempt rule "
                      "precede inference. Shared synthetic arm, release and benchmark. "
                      "No contact, inspection sensing or fixture-body collision model.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
