import json

import numpy as np

from scripts import seam_tilt_registration as reg


def test_lateral_shift_preserves_pixel_shape():
    spec = json.loads((reg.density.ROOT/"workcell-seam-diagnostics-v1.json").read_bytes())
    p = reg.pixels(spec,[.37e-6,.003],37.,0.)
    q = reg.pixels(spec,[.37e-6,.003],37.,-.25)
    np.testing.assert_allclose(q,p+[-.25e-6,0.],rtol=0.,atol=1e-18)
    np.testing.assert_allclose([reg.density.area(poly) for poly in p],spec["pixel_pitch_m"]**2,atol=1e-20)


def test_seven_nominal_positives_depend_on_registration():
    report = reg.study()
    archive = json.loads((reg.density.ROOT/"workcell-seam-tilt-registration-v1.json").read_bytes())
    def extract(data):
        return np.array([r.pop("peaks") for r in data["results"]])
    peaks = extract(report)
    np.testing.assert_allclose(peaks,extract(archive),atol=1e-12,rtol=0.)
    assert report == archive
    assert peaks.shape == (24,5,5)
    hits = peaks >= report["threshold"]
    nominal = hits[:,2,2]
    assert nominal.sum() == 7
    assert not hits[~nominal].any()
    assert (hits[nominal].sum(axis=(1,2)) == 7).all()
    assert hits[:,2,:].sum(axis=0).tolist() == [0,0,7,0,0]
    assert hits[:,:,2].sum(axis=0).tolist() == [0,7,7,7,7]
