import pytest
from scripts.prepare_beta_cad import generate


def test_hollow_section_preserves_analytic_void(tmp_path):
    pytest.importorskip('build123d')
    result = generate(tmp_path / 'case', length=.1, width=.02, height=.03, wall=.002)
    # Independent decomposition: top/bottom slabs plus nonoverlapping sidewalls.
    expected = .1 * (2 * .02 * .002 + 2 * (.03 - .004) * .002)
    assert result['step_volume_m3'] == pytest.approx(expected, rel=1e-6)
    assert result['glb_volume_relative_error'] < 1e-5
    assert (tmp_path / 'case/source.step').stat().st_size > 0
    assert result['aeropyle_tested'] is False


@pytest.mark.parametrize('wall', [0, -.001, .01, float('nan')])
def test_invalid_wall_refused_before_output(tmp_path, wall):
    with pytest.raises(ValueError):
        generate(tmp_path / 'case', length=.1, width=.02, height=.03, wall=wall)
    assert not (tmp_path / 'case').exists()
