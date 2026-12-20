from xml.etree import ElementTree as ET

from scripts.build_project_site import ROOT, render, schedule_view


def test_rendered_schedule_coverage_and_sources():
    fragment = schedule_view()
    assert fragment in render()
    assert "24 of 24 simulated development conditions passed" in fragment
    assert "39,843 N·m/rad at station 01 and 318,179 N·m/rad at station 02" in fragment
    groups = ET.fromstring(f"<div>{fragment}</div>").findall("details")
    assert len(groups) == 6
    for group, count in zip(groups, [4] * 6, strict=True):
        rows = group.findall(".//tbody/tr")
        assert len(rows) == 4
        assert sum(r.find("td").text == "Not simulated" for r in rows) == 4-count
        for link in group.findall(".//a"):
            assert (ROOT / "docs/physical_ai" / link.get("href").split("/")[-1]).is_file()
    assert fragment.count("Pass · Selection") == 2
    assert fragment.count("Pass · Follow-up") == 2
