from scripts.web_fuse_bank import build, parse


def test_cap_indices_and_names():
    doc, _ = parse(build())
    caps = {}
    for mesh in doc['meshes']:
        if mesh['name'] == 'blades':
            continue
        index = mesh['primitives'][0]['material']
        mat = doc['materials'][index]
        caps[mesh['name']] = (index, mat['name'], mat['pbrMetallicRoughness']['baseColorFactor'])
    assert len({c[0] for c in caps.values()}) == 4
    for row in ('shared', 'unique'):
        left, right = caps[row+'_left'], caps[row+'_right']
        assert (left[1] == right[1]) == (row == 'shared')
        assert left[2] == [1, 0, 0, 1]
        assert right[2] == [0, 0, 1, 1]
