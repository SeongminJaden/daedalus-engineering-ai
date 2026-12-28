import pytest

from scripts import encoder_edge_balance as study


@pytest.mark.parametrize("count,missing", [(2048, [2]), (2047, []), (0, [1, 1]), (0, [512])])
def test_impossible_events(count, missing):
    with pytest.raises(ValueError):
        study.balance(count, missing)


def test_same_signed_count_has_three_event_signatures():
    rows = study.report()["rows"]
    assert len(rows) == 24
    for row in rows:
        assert row["forward"] - row["reverse"] == row["signed"]
        assert row["absent"] + 2 * row["reverse"] == row["deficit"]
        if row["scene"] == "source":
            assert row["forward"] == 2048
    signatures = {(r["absent"], r["reverse"]) for r in rows if r["signed"] == 2024}
    assert signatures == {(0, 12), (16, 4), (24, 0)}


@pytest.mark.parametrize("missing,narrow", [(0, 6), (4, 2), (6, 0)])
def test_constructive_quadrature_event_order(missing, narrow):
    import numpy as np
    from scripts.encoder_exposure import continuous_count
    from scripts.encoder_stream import decode

    centers = np.arange(missing, 512) + .3
    widths = np.full(len(centers), .5)
    widths[:narrow] = .2
    arcs = centers[:, None] + widths[:, None] * np.array([-.5, .5])
    edges = arcs.ravel()
    # Sample just after each transition. Both channels start low.
    times = np.sort(np.r_[edges, edges + .25]) + 1e-8
    states = 2 * (np.searchsorted(edges, times) % 2) + np.searchsorted(edges, times - .25) % 2
    signed, invalid = decode(states, 0)
    assert invalid == 0
    assert signed == continuous_count(arcs) == 2024
    result = study.balance(signed, list(range(missing)))
    assert result["reverse"] == 2 * narrow
