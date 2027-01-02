from scripts.check_web_seam_loop import check


def rectangles():
    lines = []
    for x in (-100, 0, 100):
        for dx, y in [(-30, -20), (30, -20), (30, 20), (-30, 20)]:
            lines.append(f'v {(x+dx)/1000} {y/1000} 0.001')
        lines.append('l -4 -3 -2 -1 -4')
    return '\n'.join(lines) + '\n'


def test_subdivision_and_reversed_segments():
    obj = rectangles()
    assert check(obj)
    split = obj.replace('l -4 -3 -2 -1 -4', 'l 2 3 4 1', 1) + 'v -0.100 -0.020 0.001\n'
    assert check(split + 'l 2 13 1 # two halves')
    assert not check(split + 'l 1 13')  # gap
    assert not check(split + 'l 1 2\nl 1 13')  # overlap
    assert not check(split.replace('-0.100 -0.020', '-0.100 -0.019') + 'l 2 13 1')


def test_reject_extra_paths_and_missing_loop():
    obj = rectangles()
    assert not check(obj + 'l 1 3')
    assert not check(obj + 'l 1 1')
    assert not check(obj.replace('l -4 -3 -2 -1 -4', '', 1))
