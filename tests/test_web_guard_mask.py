from scripts.web_guard_mask import build, encode, parse, readout


def test_shared_alpha_and_scale_control():
    blob = build()
    assert readout(blob) == {'unit': '0111', 'scaled': '0011'}
    doc, data = parse(blob)
    rows = {m.get('name'): m['pbrMetallicRoughness'] for m in doc['materials']}
    assert rows['unit']['baseColorTexture'] == rows['scaled']['baseColorTexture']
    rows['scaled']['baseColorFactor'][3] = 1.
    assert readout(encode(doc, data)) == {'unit': '0111', 'scaled': '0111'}
