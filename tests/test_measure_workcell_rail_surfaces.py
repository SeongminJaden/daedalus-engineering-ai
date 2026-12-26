import pytest

from scripts.measure_workcell_rail_surfaces import compare
from scripts.prepare_complex_workcell_motion import build


def test_selected_rail_surface_distances_distinguish_frozen_motion():
    source, frozen = build()
    a, b = compare(source, (0., .5)), compare(frozen, (0., .5))
    def row(report, node, time):
        return next(r for r in report["rows"] if r["branch"] == "candidate"
                    and r["node"] == node and r["obstacle"] == "rail-0" and r["time_s"] == time)
    assert row(a, "pin-00-0", 0.)["surface_gap_mm"] == 0
    assert row(a, "pin-00-0", .5)["surface_gap_mm"] == pytest.approx(4., abs=.001)
    assert row(b, "pin-00-0", .5)["surface_gap_mm"] == 0
    with pytest.raises(ValueError):
        compare(source, (float("nan"),))
