import hashlib
import json
from pathlib import Path

from PIL import Image
from scripts import plot_web_instance_evidence as plot


def test_visual_archive_matches_render():
    png, report = plot.audit()
    archive = json.loads(Path("docs/physical_ai/web-instance-visual-v1.json").read_text())
    assert report == archive
    path = Path("docs/physical_ai/figures/web-instance-uv-controls.png")
    assert png == path.read_bytes()
    assert hashlib.sha256(png).hexdigest() == report["png_sha256"]
    with Image.open(path) as image:
        assert image.size == (808, 680)
    assert all(r["changed_unsafe_pixels"] > 0 for r in report["rows"])
    assert max(r["max_shared_rgb_error"] for r in report["rows"]) < .02
