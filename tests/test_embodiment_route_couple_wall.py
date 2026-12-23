import json
import math
from pathlib import Path
import pytest
from projects.manipulator import embodiment_route_couple_wall as m


def test_archive_and_section_properties_crosscheck():
    r=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-route-couple-wall-v1.json"
    assert json.loads(json.dumps(r))==json.loads(path.read_text())
    for c in r["cases"]:
        w,h,t=.05,.07,c["wall_mm"]/1000
        iy=(h*w**3-(h-2*t)*(w-2*t)**3)/12
        iz=(w*h**3-(w-2*t)*(h-2*t)**3)/12
        for p in c["samples"]:
            d=p["demand"]
            mx,my,mz=d["moment_local_nm"]
            normal=abs(my)*w/(2*iy)+abs(mz)*h/(2*iz)
            shear=mx/(2*(w-t)*(h-t)*t)
            assert d["peak_von_mises_pa"]==pytest.approx(math.hypot(normal,math.sqrt(3)*shear))


def test_gauge_tradeoff_preserves_pose_identity():
    r=m.study()
    for length in (-.02,0.):
        thick,mid,thin=[c for c in r["cases"] if c["forearm_change_m"]==length]
        assert thick["design_sha256"]==thick["parent_design_sha256"]
        assert thick["forearm_mass_kg"]>mid["forearm_mass_kg"]>thin["forearm_mass_kg"]
        for k in ("worst_angle_rad","worst_stress_pa"):
            assert thick[k]<mid[k]<thin[k]
        for a,b,c in zip(thick["samples"],mid["samples"],thin["samples"]):
            assert a["q_sha256"]==b["q_sha256"]==c["q_sha256"] and a["demand"]["moment_local_nm"]==c["demand"]["moment_local_nm"]
