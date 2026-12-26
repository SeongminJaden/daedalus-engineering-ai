"""Model texture mip residency for pinned synthetic APP sources."""
import argparse
import json

from scripts.screen_app_source_allocations import source_row
from scripts.screen_app_scene_residency import mip_bytes


def levels(width, height):
    if type(width) is not int or type(height) is not int or min(width,height) < 1:
        raise ValueError("Positive integer texture dimensions required")
    result = []
    while True:
        result.append(dict(width=width, height=height, rgba8_bytes=width*height*4))
        if width == height == 1:
            return result
        width, height = max(1,width//2), max(1,height//2)


def review(digest, first_level):
    if type(first_level) is not int or first_level < 0:
        raise ValueError("Nonnegative integer first mip required")
    row = source_row(digest)
    textures, resident = [], 0
    for image in row["images"]:
        chain = levels(image["width"], image["height"])
        if first_level >= len(chain):
            raise ValueError("First mip is beyond a texture's chain")
        full = sum(x["rgba8_bytes"] for x in chain)
        if full != mip_bytes(image["width"], image["height"]):
            raise ValueError("Mip chain disagrees with pinned model")
        kept = sum(x["rgba8_bytes"] for x in chain[first_level:])
        resident += kept
        textures.append(dict(width=image["width"], height=image["height"], levels=len(chain),
                             full_bytes=full, modeled_resident_bytes=kept))
    full_total = row["mip_rgba8_bytes"]
    if sum(t["full_bytes"] for t in textures) != full_total:
        raise ValueError("Texture totals disagree with pinned model")
    return dict(schema="daedalus.app_mip_residency.v1", source_sha256=digest, source_file=row["name"],
                first_resident_level=first_level, textures=textures, geometry_bytes=row["packed_geometry_bytes"],
                full_texture_bytes=full_total, modeled_texture_bytes=resident,
                modeled_scene_bytes=row["packed_geometry_bytes"]+resident,
                modeled_texture_savings_bytes=full_total-resident, execution_authorized=False,
                scope="Hypothetical RGBA8 mip residency. No evidence that APP streams mips or that "
                      "reduced detail preserves task quality. Driver, caches and scratch are excluded.")


def audit():
    from scripts.plan_app_residency_controls import REPORT
    rows = json.loads(REPORT.read_text())["rows"]
    source = max(rows, key=lambda r:r["single_scene_bytes"])
    return dict(schema="daedalus.app_mip_residency_control.v1", synthetic=True,
                rows=[review(source["sha256"], i) for i in (0,1,2,3)])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-sha256")
    p.add_argument("--first-level", type=int, default=0)
    args = p.parse_args()
    print(json.dumps(review(args.source_sha256,args.first_level) if args.source_sha256 else audit(),
                     indent=2, allow_nan=False))
