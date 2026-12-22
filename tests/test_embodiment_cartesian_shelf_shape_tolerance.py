import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator import embodiment_cartesian_shelf_shape_tolerance as study


def test_exact_archive_and_independent_section_and_beam_calculations():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-shelf-shape-tolerance-v1.json"
    report = study.study()
    assert path.read_text()==json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n"
    parent=study.wall.base.retime.policy.segments.load(*study.SOURCE)
    for shape,g in report["groups"].items():
        assert {tuple(c["offset_mm"]) for c in g["corners"]}==set(study.OFFSETS)
        for c in g["corners"]:
            props=c["section"]
            width,height,t=np.asarray(props["dims_mm"])*.001
            w,h=width-2*t,height-2*t
            L=props["beam"]["length_m"]
            area=width*height-w*h
            iy=(height*width**3-h*w**3)/12
            iz=(width*height**3-w*h**3)/12
            assert props["section_modulus_y_m3"]==pytest.approx(2*iy/width)
            assert props["section_modulus_z_m3"]==pytest.approx(2*iz/height)
            np.testing.assert_allclose(props["inertia_centroid_kg_m2"],
                2700*L*np.array([iy+iz,iy+area*L**2/12,iz+area*L**2/12]),rtol=1e-12)
            for src,r in zip(g["sources"],c["responses"],strict=True):
                nominal=next(p for p in parent["cells"] if p["shape_id"]==shape and p["policy"]==src["policy"])
                run=next(s for s in nominal["runs"] if s["plant_hz"]==src["plant_hz"])
                assert src["structural_sha256"]==run["structural_sha256"]
                tip=run["peaks"]["tip_displacement_m"]["tip_local_m"]
                # At fixed load the two independent displacement components scale by inverse EI.
                beam=nominal["beam"]
                expected=np.hypot(tip[1]*beam["ei_z_nm2"]/props["beam"]["ei_z_nm2"],
                                  tip[2]*beam["ei_y_nm2"]/props["beam"]["ei_y_nm2"])
                assert r["deflection_m"]==pytest.approx(expected,rel=1e-12,abs=1e-16)


def test_ranking_witnesses_include_independent_reversals():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-cartesian-shelf-shape-tolerance-v1.json"
    j=json.loads(path.read_bytes())
    for t,metrics in j["comparisons"].items():
        for k,data in metrics.items():
            assert data["matched"]["taller_lower"]==8
            result=data["independent"]
            assert result["taller_lower"]+result["ties"]+result["taller_higher"]==64
            assert result["taller_higher"]==(16 if k=="stress_pa" else 13 if t=="2" else 0)
            for name in ("maximum","minimum"):
                w=result[name]
                def value(dims,offset):
                    return next(c["worst"][k] for c in j["groups"][dims+"x"+t]["corners"] if c["offset_mm"]==offset)
                assert w["delta"]==value("40x80",w["tall_offset_mm"])-value("50x70",w["short_offset_mm"])
