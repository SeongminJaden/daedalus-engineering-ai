import io

from PIL import ImageFilter, ImageOps
import pytest
import trimesh

from scripts.compare_app_inspection_contrast import compare, source_bytes


def damaged(mode):
    scene = trimesh.load_scene(io.BytesIO(source_bytes()), file_type="glb", process=False)
    mesh = next(iter(scene.geometry.values()))
    material = mesh.visual.material
    if mode == "blur":
        material.baseColorTexture = material.baseColorTexture.filter(ImageFilter.GaussianBlur(4))
    elif mode == "invert":
        material.baseColorTexture = ImageOps.invert(material.baseColorTexture.convert("RGB"))
    else:
        mesh.visual = trimesh.visual.ColorVisuals(mesh=mesh)
    return scene.export(file_type="glb")


def test_source_and_blur():
    good = compare(source_bytes(), 0)
    assert good["status"] == "within_screen"
    assert good["source_contrast"] == [255., 255., 255.]
    assert compare(damaged("blur"), 10)["status"] == "outside_screen"


def test_polarity_and_missing_texture():
    assert compare(damaged("invert"), 10)["supplied_contrast"] == [-255., -255., -255.]
    assert compare(damaged("invert"), 10)["status"] == "outside_screen"
    missing = compare(damaged("missing"), 10)
    assert missing["status"] == "review_incomplete" and missing["supplied_contrast"] == [None]*3


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -1, True])
def test_invalid_threshold(value):
    with pytest.raises(ValueError):
        compare(source_bytes(), value)
