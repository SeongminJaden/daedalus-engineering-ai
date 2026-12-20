"""Complete the frozen 24-cell evidence grid and summarize its station-wise extrema."""
from . import embodiment_wall_profile_second_upper as upper
from .embodiment_wall_profile_evidence_extension import Batch, v1

PRIMARY_FILE = "embodiment-wall-profile-second-upper-v1.json"
PRIMARY_SHA = "8d7d052e71603921b71d4223516690294ac11f0e96b0e05bb00a196d90813634"
BATCH = Batch(7, upper.PARENT_FILE, upper.PARENT_SHA, PRIMARY_FILE, PRIMARY_SHA,
              upper.TASK, upper.TASK_SHA, 5.98, upper.CELLS)


def extrema(rows):
    """Preserve every tied witness, or return unknown when a station metric is incomplete."""
    result = {}
    for metric, select in (("transfer_rms_m", max), ("effective_margin_nm_rad", min),
                           ("peak_displacement_m", max), ("forearm_mass_kg", max)):
        if not rows or any(r["metrics"] is None or r["metrics"][metric] is None for r in rows):
            result[metric] = None
            continue
        value = select(r["metrics"][metric] for r in rows)
        result[metric] = dict(value=value, witnesses=[
            {k:r[k] for k in v1.KEYS} for r in rows if r["metrics"][metric] == value])
    return result


def study():
    report = BATCH.load()
    report["station_extrema"] = {station:extrema([r for r in report["records"] if r["station"] == station])
                                 for station in v1.STATIONS}
    return report


if __name__ == "__main__":
    v1.cli(study, __doc__)
