"""Compare the 28 Dec WEB QA size reading with the archived 11 Dec GLB pair."""
import hashlib
import json
from pathlib import Path
import struct
import sys


def check(folder):
    receipt = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/physical_ai/mirrored-jaws-web-409.json").read_text())
    sizes = {}
    for key, name in [("source", "mirrored.glb"), ("export", "mirrored.low.glb")]:
        data = (folder/name).read_bytes()
        if struct.unpack_from("<4sII", data) != (b"glTF", 2, len(data)):
            raise ValueError("GLB length or version mismatch")
        if hashlib.sha256(data).hexdigest() != receipt[key]["sha256"]:
            raise ValueError("Different artifact, do not compare as the archived pair")
        sizes[key] = len(data)
    qa_in, qa_out = 1292, 8761
    if sizes["source"] != qa_in:
        raise ValueError("Different input size")
    return dict(job=409, source_bytes=qa_in, archived_glb_bytes=sizes["export"],
                qa_file_bytes=qa_out, difference_bytes=qa_out-sizes["export"],
                archived_growth_pct=100*(sizes["export"]/qa_in-1),
                qa_growth_pct=100*(qa_out/qa_in-1),
                scope="QA file size was transcribed from WEB Reports. Processing stage unknown.")


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
