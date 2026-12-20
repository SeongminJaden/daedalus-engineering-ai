from fractions import Fraction
import json
import math
from projects.manipulator import embodiment_fixture_section_adoption_design as s


def test_additive_sensitivity_boundaries():
    assert s.sensitivity(s.BUDGET)["status"]=="changes_within_band"
    assert s.sensitivity(s.BUDGET+2*s.BAND)["status"]=="fails_band"
    assert s.sensitivity(s.BUDGET-2*s.BAND)["status"]=="passes_band"
    assert s.sensitivity(s.BUDGET)["lower_margin_m"]==-s.BAND


def test_nominal_drawings_pass_full_loss_interval_and_lower_neighbor_fails():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-design-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-adoption-three-v1.json",s.THREE_SHA)
    assert [r["updates"] for r in d["schedules"]]==[1,2,3,4]
    for row,label in zip(d["schedules"],s.LABELS,strict=True):
        nominal=row["sizing"]["minimum_nominal_nm_rad"]
        min_k=Fraction(nominal)*9/10
        prev=Fraction(math.nextafter(nominal,-math.inf))*9/10
        assert prev<row["sizing"]["required_effective_nm_rad"]<=min_k
        for c in row["cases"]:
            archived,=(a[label] for a in old["cases"] if a["indicated_mm"]==c["indicated_mm"])
            lo,hi=c["stiffness_interval_nm_rad"]
            assert lo<=min_k and (hi is None or nominal<=hi)
            assert c["peak_displacement_m"]==archived["peaks"]["displacement_m"]["displacement_m"]
        assert row["worst_transfer_rms_m"]==max(c["transfer_rms_m"] for c in row["cases"])
