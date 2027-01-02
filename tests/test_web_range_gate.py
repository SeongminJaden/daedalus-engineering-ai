import pytest

from scripts.check_web_range_gate import check


SCAN = """o Filtered
v -.02 0 0
v -.01 0 0
v 0 .03 0
v .01 0 0
v .02 0 0
p -1 -2 -4 -5
o Raw
v -.02 0 .05
v -.01 0 .05
v 0 .03 .05
v .01 0 .05
v .02 0 .05
p 6 7 8 9 10
o Deck
v 0 -.01 0
v .01 -.01 0
v 0 -.01 .01
f 11 12 13
"""


def test_scan_accepts_reordered_indices_and_ignores_unused_vertices():
    assert check(SCAN)


def test_scan_rejects_stray_return_and_equal_count_substitutions():
    assert not check(SCAN + 'o Stray\np 3\n')
    assert not check(SCAN.replace('-4 -5', '-3 -5'))
    assert not check(SCAN.replace('8 9 10', '8 9 9'))


@pytest.mark.parametrize('index', ['0', '-14', '14'])
def test_invalid_indices(index):
    with pytest.raises(ValueError):
        check(SCAN + 'p ' + index)
