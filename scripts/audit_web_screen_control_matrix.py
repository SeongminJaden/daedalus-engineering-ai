"""Compare identity, omitted-screen and displaced-screen local WEB controls."""
import json

from scripts import audit_web_scene_bounds as bounds
from scripts import audit_web_screen_clearance as clearance
from scripts import audit_web_screen_connectivity as connectivity
from scripts import audit_web_temporal_visibility as visibility
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_occlusion_workcell import SCREEN, digest, prepare


def displaced(source, offset_m=0.002):
    document, binary = parse(source)
    node, = [n for n in document["nodes"] if n.get("name") == SCREEN]
    position = node["translation"]
    node["translation"] = [position[0] + offset_m, *position[1:]]
    return encode(document, binary)


def audit():
    source, omitted = prepare()
    controls = {"identity": source, "screen_omitted": omitted,
                "screen_shifted_2mm": displaced(source)}
    rows = {}
    for name, blob in controls.items():
        b = bounds.compare(blob)
        c = connectivity.compare(blob)
        g = clearance.compare(blob, times=(.5,))
        v = visibility.compare(blob, times=(.5,), views=("elevated", "original"))
        hashes = {(r["source_sha256"], r["supplied_sha256"]) for r in (b, c, g, v)}
        if hashes != {(digest(source), digest(blob))}:
            raise ValueError("Control measurements do not share source and return")
        rows[name] = dict(sha256=digest(blob),
                          bounds=dict(missing=b["missing_nodes"],
                                      max_axis_error_mm=b["max_axis_error_mm"],
                                      changed=sorted(b["changed_nodes"])),
                          connectivity=dict(missing=c["missing_nodes"],
                                            changed=sorted(c["changed_nodes"])),
                          clearance=dict(status=g["status"], rows=g["rows"]),
                          visibility=dict(status=v["status"], rows=v["rows"]))
    return dict(schema="daedalus.web_screen_control_matrix.v1", source_sha256=digest(source),
                sample_time_s=.5, views=["elevated", "original"], controls=rows,
                scope="Local synthetic controls only. Surface gaps and camera rays are sampled "
                      "at one pose. No optimizer output, rendered detection or service defect is established.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2, allow_nan=False))
