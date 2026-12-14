"""Distinguish a constant channel bias from time-varying errors in job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid


def split_error(difference,budget):
    """Minimum time-varying allowance at fixed total per-channel budget."""
    values = np.asarray(difference)
    if (values.ndim != 1 or not len(values) or not np.all(np.isfinite(values))
            or not np.isfinite(budget) or budget < 0):
        raise ValueError("Expected finite series and nonnegative error budget")
    lo,hi = float(values.min()), float(values.max())
    if max(abs(lo),abs(hi)) > 4*budget:
        return None
    # The two competing explanations each have a left and a right sensor.
    # Assign equal and opposite corrections to all four channel terms.
    return dict(bias_per_channel=(lo+hi)/8,jitter_per_channel=(hi-lo)/8,
                minimum_index=int(values.argmin()),maximum_index=int(values.argmax()))


def study(data):
    ref = json.loads((data/"workcell-web-400-roller-persistence.json").read_text())
    ids = [r["phase"] for r in ref["rows"] if r["matches"]==len(ref["angles_deg"])]
    _,ticks,loads = force_grid(data,window=(ref["command_deg"],None),phase_ids=ids)
    delta = (loads["decoded"]-loads["source"])[:,0,:,0,:]
    series = delta[:,:,0]-delta[:,:,2]
    rows = []
    for phase,d in zip(ids,series):
        result = split_error(d,ref["channel_error"])
        if result is None:
            raise ValueError("Archived pointwise match did not replay")
        rows.append(dict(phase=phase,web_minus_source_outer_difference=d.tolist(),**result))
    return dict(job=ref["job"],center=ref["center"],channel_error=ref["channel_error"],
                angles_deg=(ticks[0]/1000).tolist(),rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
