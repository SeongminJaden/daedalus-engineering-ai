import numpy as np

from scripts.check_web_cable_view import score


def test_matching_order_with_and_without_gaps():
    background, orange, teal = [70, 79, 85], [129, 92, 50], [59, 112, 110]

    def frame(rows):
        pixels = np.array([background] + rows*4 + [background], dtype=np.uint8)
        return np.repeat(pixels[:, None], 20, axis=1)

    assert score(frame([orange, background, teal, background]), 20) == (18, 18, 18)
    assert score(frame([orange, teal]), 20) == (18, 18, 0)
    assert score(frame([teal, background, orange, background]), 20) == (18, 0, 0)
