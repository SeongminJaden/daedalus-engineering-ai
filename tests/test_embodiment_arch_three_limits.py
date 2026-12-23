from copy import deepcopy
import json

import pytest
from projects.manipulator import embodiment_arch_three_limits as m


@pytest.fixture(scope="module")
def reports():
    return m.actuator.archive.study(), m.actuator.study([3.]*6), json.loads(m.COMPLIANCE.read_text())


def test_checked_archive_and_frontier_transitions(reports):
    args = (50000., [3.]*6)
    current = m.screen(*reports, *args, 1.2e-6)
    saved = json.loads(m.COMPLIANCE.with_name("embodiment-arch-three-limits-v1.json").read_text())
    assert saved.pop("compliance_file_sha256") == m.FILE_SHA
    assert current == saved
    assert current["nondominated_feasible_walls_mm"] == [3]
    thin = current["cases"][0]
    assert len(thin["failures"]) > 0 and all(f["criterion"]=="max_tcp_displacement_m" for f in thin["failures"])
    assert m.screen(*reports, *args, thin["peaks"]["max_tcp_displacement_m"])["nondominated_feasible_walls_mm"] == [2, 3]
    assert not m.screen(*reports, 50000., [2.]*6, 2e-6)["nondominated_feasible_walls_mm"]
    assert all(c["status"] == "unassessed" for c in m.screen(*reports, *args)["cases"])


def test_missing_response_and_changed_lineage(reports):
    s,t,c = reports
    modified = deepcopy(c)
    modified["samples"][0]["response"] = None
    r = m.screen(s,t,modified,50000.,[3.]*6,2e-6)
    assert r["cases"][0]["status"] == "unassessed"
    modified["samples"][0]["reference_sha256"] = "changed"
    with pytest.raises(ValueError, match="mismatch"):
        m.screen(s,t,modified)
