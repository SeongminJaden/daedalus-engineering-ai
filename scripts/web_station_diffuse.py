"""Test which UV set selects the diffuse status tile in an OBJ export."""
import hashlib
from pathlib import Path

from scripts.prepare_animated_slide import encode, parse
from scripts.web_station_lamps import build, samples


def source():
    doc, data = parse(build())
    for material in doc["materials"]:
        pbr = material["pbrMetallicRoughness"]
        pbr["baseColorFactor"] = [1, 1, 1, 1]
        pbr["baseColorTexture"] = material.pop("emissiveTexture")
        del material["emissiveFactor"]
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/station-diffuse-001/station-diffuse-001.glb")
    raw = source()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit("Existing source differs")
    print(len(raw), hashlib.sha256(raw).hexdigest(), samples(raw), samples(raw, True))
