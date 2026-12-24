import hashlib
import json

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_arch_preparation_wall as study


def test_source_roster_and_single_design_change():
    report=json.loads(study.ARCHIVE.read_bytes())
    src=json.loads(study.straight.ARCHIVE.read_bytes())
    for name,sha in report["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/name).read_bytes()).hexdigest()==sha
    for name,case in report["cases"].items():
        old=study.parent.bc._changed_forearm_length(study.parent.bc.build_arm(),-.02 if name=="short" else 0.)
        changed=old.model_copy(deep=True)
        changed.link("forearm").genome.section.wall_thickness_m=.0045
        assert study.parent.bc._digest(changed.model_dump(mode="json"))==case["revised"]["design_sha256"]
        assert case["control"]["design_sha256"]==src["cases"][name]["design_sha256"]
        assert case["policy_execution"] is None
        for r,prev in zip(case["rows"],src["cases"][name]["rows"],strict=True):
            assert r["q_rad"]==prev["q_rad"] and r["pair_count"]==10
            np.testing.assert_array_equal(forward_kinematics(old,r["q_rad"]).tool,forward_kinematics(changed,r["q_rad"]).tool)
        assert case["summary"]["failed_indices"]==[r["index"] for r in case["rows"] if not all(r["checks"].values())]


def test_analytic_mass_inertia_and_stiffness():
    for c in json.loads(study.ARCHIVE.read_bytes())["cases"].values():
        for key,t in (("control",.004),("revised",.0045)):
            design=c[key]
            beam=design["beam"]
            w,h,L=.05,.07,beam["length_m"]
            wi,hi=w-2*t,h-2*t
            density=2700.
            assert beam["mass_kg"]==pytest.approx(density*L*(w*h-wi*hi))
            ixx=density*L*(w*h*(w*w+h*h)-wi*hi*(wi*wi+hi*hi))/12
            assert design["com_inertia_kg_m2"][0][0]==pytest.approx(ixx)
            assert sorted([beam["ei_y_nm2"],beam["ei_z_nm2"]])==pytest.approx(
                sorted(beam["modulus_pa"]*v/12 for v in (w*h**3-wi*hi**3,h*w**3-hi*wi**3)))
