from scripts.web_station_lamps import build, parse, samples


def test_emission_coordinates():
    raw = build()
    assert raw == build()
    doc, _ = parse(raw)
    parts = {m["name"]: m["primitives"][0] for m in doc["meshes"]}
    assert parts["station"]["material"] != parts["reference"]["material"]
    assert "TEXCOORD_1" not in parts["reference"]["attributes"]
    green = (0, 255, 0)
    assert samples(raw) == {"station": green, "reference": green}
    assert samples(raw, force_zero=True) == {"station": (255, 154, 0), "reference": green}


def test_diffuse_coordinates():
    from scripts.web_station_diffuse import source

    raw = source()
    doc, _ = parse(raw)
    assert all("emissiveTexture" not in m for m in doc["materials"])
    green = (0, 255, 0)
    assert samples(raw) == {"station": green, "reference": green}
    assert samples(raw, force_zero=True) == {"station": (255, 154, 0), "reference": green}
