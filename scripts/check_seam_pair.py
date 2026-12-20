"""Check the three duplicated vertices of the pinned seam fixture before comparison."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import struct

from scripts.check_workcell_parent import ROOT, manifest

REFERENCE = "f8f5ffe24a380d3e4f979661eb8957f5cbc02486459fb657c2ef284d4321df20"


def payload(blob):
    doc = manifest(blob)
    doc["asset"].pop("generator", None)
    start = 20 + struct.unpack_from("<I", blob, 12)[0]
    size, kind = struct.unpack_from("<I4s", blob, start)
    data = blob[start+8:]
    if kind != b"BIN\0" or size != len(data) or size != 1990692:
        raise ValueError("Expected the merged seam fixture binary layout")
    return doc, data


def compare(control, shifted):
    raw = (ROOT / "workcell-seam-precision-v1.json").read_bytes()
    if sha256(raw).hexdigest() != REFERENCE:
        raise ValueError("Unexpected seam reference")
    digest = sha256(control).hexdigest()
    known = {r["control_sha256"]: r["x_origin_m"] for r in json.loads(raw)["results"]}
    if digest not in known:
        raise ValueError("Unknown control")
    a, before = payload(control)
    b, after = payload(shifted)
    # The pinned layout ends with three binary32 XYZ triples for the detached face.
    if a != b or before[:-36] != after[:-36]:
        raise ValueError("Change outside the isolated patch")
    delta = [(v-u)*1e6 for u, v in zip(struct.unpack("<9f", before[-36:]), struct.unpack("<9f", after[-36:]))]
    if not all(math.isfinite(x) for x in delta) or any(x for i, x in enumerate(delta) if i % 3):
        raise ValueError("Expected finite X displacement only")
    offsets = delta[::3]
    status = "preserved" if all(abs(x-2) <= .1 for x in offsets) else "distorted" if any(offsets) else "collapsed"
    return dict(control_sha256=digest, shifted_sha256=sha256(shifted).hexdigest(),
                x_origin_m=known[digest], x_offsets_um=offsets, status=status)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("control", type=Path)
    parser.add_argument("shifted", type=Path)
    args = parser.parse_args()
    try:
        report = compare(args.control.read_bytes(), args.shifted.read_bytes())
    except (ValueError, KeyError, OSError, struct.error) as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2, allow_nan=False))
    return int(report["status"] != "preserved")


if __name__ == "__main__":
    raise SystemExit(main())
