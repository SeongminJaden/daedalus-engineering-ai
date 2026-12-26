from itertools import product

import pytest

from projects.manipulator import embodiment_coverage_wall_interval as study


def test_independent_corner_stresses_in_interval():
    for w,h,t in ((.04,.08,.00356),(.05,.07,.0035)):
        base = study.section_terms(w,h,t)
        for dt in (-.0001,.0001):
            alt = study.section_terms(w,h,t+dt)
            ratios = [a/b for a,b in zip(base,alt,strict=True)]
            for force,my,mz in product((-3,1),(0,1.5),(-2,.5)):
                def peak(terms):
                    area,ix,iy = terms
                    return max(abs(force/area+j*my*w/(2*iy)+k*mz*h/(2*ix)) for j,k in product((-1,1),repeat=2))
                ratio = peak(alt)/peak(base)
                assert min(ratios)-1e-12 <= ratio <= max(ratios)+1e-12
    with pytest.raises(ValueError):
        study.section_terms(.04,.08,.021)


def test_nominal_parity_and_changed_choice():
    for n in (1,2):
        d = study.audit(n,offsets=(0,))["decision"]["body"]
        assert d["selected"] == d["nominal_receipt"]["body"]["selected"]
    result = study.audit()
    body = result["decision"]["body"]
    assert body["nominal_receipt"]["body"]["selected"] == study.prior.SECTIONS[1]
    assert body["selected"] == study.prior.SECTIONS[0]
    assert body["development"][study.prior.SECTIONS[1]][0]["cases"][0]["stress_pa"][0] > 92000
    assert result["changed_plant_closed_loop"] is None
    assert all(c["changed_plant_requested_nm"] is None for marks in body["development"].values()
               for m in marks for c in m["cases"] if c["offset_mm"])


def test_transfer_censoring_and_isolation(monkeypatch):
    original = study.audit()
    assert all(c["stress_pa"] is None and c["status"] == "policy_abstained"
               for m in original["transfer"]["offset_bore"]["marks"] for c in m["cases"])
    data = study.prior.read_verified()
    for row in data["rows"]:
        if row["family"] == "clip_tower" and row["metrics"]:
            row["metrics"]["stress_pa"] *= 10
    monkeypatch.setattr(study.prior,"read_verified",lambda:data)
    changed = study.audit()
    assert changed["decision"] == original["decision"]
    assert changed["transfer"] != original["transfer"]
    blocked = study.audit(caps=dict(study.prior.DEFAULT_CAPS,mass_kg=1.15))
    assert blocked["decision"]["body"]["selected"] is None
    assert all(f["marks"] is None for f in blocked["transfer"].values())
