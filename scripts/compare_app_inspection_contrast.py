"""Compare signed checker transitions on the pinned APP inspection target."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from scripts.compare_app_color_target import sample
from scripts.plan_app_input_controls import ROOT, read_pinned

PIXELS = ((40, 80), (44, 80), (101, 150), (105, 150), (240, 331), (244, 331))
PROBES = tuple(((x + .5) / 512, 1 - (y + .5) / 512, 0) for x, y in PIXELS)


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def source_bytes():
    name = "inspection-grid-16.glb"
    row = next(r for r in read_pinned("app-input-limits-v1.json")["cases"] if r["file"] == name)
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        blob = archive.read(name)
    if row["status"] != "verified" or digest(blob) != row["sha256"]:
        raise ValueError("Inspection target source digest mismatch")
    return blob


def contrasts(probes):
    result = []
    for a, b in zip(probes[::2], probes[1::2], strict=True):
        if a["status"] != "measured" or b["status"] != "measured":
            result.append(None)
        else:
            # Signed encoded RGB average preserves polarity of each transition.
            result.append((sum(b["rgb"]) - sum(a["rgb"])) / 3)
    return result


def compare(output, tolerance):
    if type(tolerance) not in (int, float) or not 0 <= tolerance <= 255:
        raise ValueError("Expected finite contrast tolerance in [0,255]")
    source = source_bytes()
    ref = contrasts(sample(source, PROBES))
    got = contrasts(sample(output, PROBES))
    errors = [abs(a-b) if a is not None and b is not None else None for a, b in zip(ref, got)]
    status = ("review_incomplete" if any(e is None for e in errors) else
              "within_screen" if max(errors) <= tolerance else "outside_screen")
    return dict(schema="daedalus.app_inspection_contrast.v1", source_sha256=digest(source),
                supplied_sha256=digest(output), probes_m=PROBES, source_contrast=ref,
                supplied_contrast=got, absolute_errors=errors, tolerance=tolerance, status=status,
                scope="Three signed encoded-RGB transitions at fixed world probes, nearest texel only.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--tolerance", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(compare(args.output.read_bytes(), args.tolerance), indent=2, allow_nan=False))
