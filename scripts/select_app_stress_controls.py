"""Select an authored APP control under explicit local quality and payload budgets."""
import json
import math
from pathlib import Path

from PIL import Image
import io

from scripts.audit_app_stress_texture import digest, reference
from scripts.benchmark_app_stress_sources import CASES
from scripts.audit_app_texture_minification import compare_images
from scripts.prepare_animated_slide import parse
from scripts.plan_app_input_controls import read_pinned

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
BENCHMARK_SHA = "144f03451f279b720b3dca70c4af19a3c216920b48a4818a052514af39d7dee2"
SCENARIOS = {
    "loose": dict(height_rms_mm=.02, image_max_rgb=255, payload_bytes=120_000_000),
    "geometry": dict(height_rms_mm=.001, image_max_rgb=255, payload_bytes=120_000_000),
    "texture": dict(height_rms_mm=.02, image_max_rgb=2, payload_bytes=120_000_000),
    "combined": dict(height_rms_mm=.001, image_max_rgb=2, payload_bytes=120_000_000),
    "combined_limited": dict(height_rms_mm=.001, image_max_rgb=2, payload_bytes=100_000_000),
}


def image_bytes(blob):
    doc, data = parse(blob)
    image, = doc["images"]
    view = doc["bufferViews"][image["bufferView"]]
    if view["buffer"] != 0:
        raise ValueError("External image")
    start, size = view.get("byteOffset", 0), view["byteLength"]
    if start < 0 or start+size > len(data):
        raise ValueError("Invalid image range")
    return data[start:start+size]


def choose(rows, budget):
    fields = {"height_rms_mm", "image_max_rgb", "payload_bytes"}
    if set(budget) != fields or any(type(v) not in (int, float) or not math.isfinite(v) or v < 0
                                    for v in budget.values()):
        raise ValueError("Invalid budget")
    eligible, rejected = [], {}
    for name, row in rows.items():
        failures = [key for key in budget if type(row.get(key)) not in (int, float)
                    or not math.isfinite(row[key]) or row[key] < 0 or row[key] > budget[key]]
        if failures:
            rejected[name] = failures
        else:
            eligible.append(name)
    selected = min(eligible, key=lambda name: (rows[name]["payload_bytes"], name), default=None)
    return dict(eligible=sorted(eligible), rejected=rejected, selected=selected)


def audit():
    raw = (ROOT / "app-stress-source-benchmark-v1.json").read_bytes()
    if digest(raw) != BENCHMARK_SHA:
        raise ValueError("Benchmark digest mismatch")
    benchmark = {r["file"]: r for r in json.loads(raw)["cases"]}
    payloads = {r["file"]: r for r in read_pinned("app-input-payload-v1.json")["cases"]}
    reference_image = image_bytes(reference(CASES[3]))
    image_metrics, rows = {}, {}
    for name in CASES:
        blob = reference(name)
        bench, payload = benchmark[name], payloads[name]
        if digest(blob) != bench["sha256"] or digest(blob) != payload["sha256"]:
            raise ValueError("Source lineage mismatch")
        geometry = bench["geometry"]
        if geometry["measured"] != geometry["probes"] or geometry["missing"] or geometry["ambiguous"]:
            raise ValueError("Incomplete geometry evidence")
        encoded = image_bytes(blob)
        image_sha = digest(encoded)
        if image_sha not in image_metrics:
            if encoded == reference_image:
                image_metrics[image_sha] = 0.
            else:
                with Image.open(io.BytesIO(reference_image)) as a, Image.open(io.BytesIO(encoded)) as b:
                    image_metrics[image_sha] = compare_images(a, b)["max_absolute_rgb_error"]
        rows[name] = dict(source_sha256=digest(blob), image_sha256=image_sha,
                          height_rms_mm=geometry["rms_mm"], image_max_rgb=image_metrics[image_sha],
                          payload_bytes=payload["hypothetical_payload_bytes"])
    return dict(schema="daedalus.app_stress_control_selection.v1", benchmark_sha256=BENCHMARK_SHA,
                reference=CASES[3], rows=rows, budgets=SCENARIOS,
                decisions={k: choose(rows, b) for k, b in SCENARIOS.items()},
                scope="Authored source alternatives. Height RMS against the analytic field at 289 "
                      "probes, encoded image max error after 256-square area reduction against the "
                      "high-resolution source, and hypothetical payload. No APP output or GPU cost.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
