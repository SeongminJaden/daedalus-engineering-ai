"""Select a packed bushing resolution under geometry and camera screens."""
import json

from scripts import audit_web_bushing_camera as camera
from scripts import choose_web_bushing_resolution as choose
from scripts import pack_web_bushing_candidate as pack

MAX_VISIBLE_DEPTH_ERROR_MM = .5


def audit():
    source, manifest = choose.export.candidate()
    rows = []
    for grid in choose.GRID_M:
        blob = pack.compact(choose.clustered(source, grid), source)
        bore = choose.bore.audit(blob)
        a, b = bore["reference_topology"], bore["supplied_topology"]
        topology = all(a[k] == b[k] for k in
                       ("components", "boundary_edges", "nonmanifold_edges", "degenerate_triangles"))
        views = camera.compare(blob)["rows"]
        lost = sum(count for row in views for transition, count in row["transitions"].items()
                   if transition.startswith("visible_to_") and transition != "visible_to_visible")
        depth = [r["max_paired_visible_depth_error_mm"] for r in views
                 if r["max_paired_visible_depth_error_mm"] is not None]
        worst = max(depth) if depth else None
        camera_pass = lost == 0 and worst is not None and worst <= MAX_VISIBLE_DEPTH_ERROR_MM
        rows.append(dict(grid_m=grid, sha256=choose.export.spacing.digest(blob), bytes=len(blob),
                         triangles=b["triangles"], topology_preserved=topology, bore_status=bore["status"],
                         max_radial_error_mm=bore["max_radial_error_mm"], lost_visible_rays=lost,
                         max_visible_depth_error_mm=worst, camera_pass=camera_pass,
                         eligible=topology and bore["status"] == "within_screen" and camera_pass))
    eligible = [r for r in rows if r["eligible"]]
    selected = min(eligible, key=lambda r: (r["bytes"], r["triangles"])) if eligible else None
    return dict(schema="daedalus.web_camera_bushing_choice.v1", source_sha256=manifest["glb_sha256"],
                source_bytes=len(source), max_visible_depth_error_mm=MAX_VISIBLE_DEPTH_ERROR_MM,
                options=rows, selected=selected,
                scope="Local packed scene selection under sampled bore, topology and static camera "
                      "screens. No WEB service execution, continuous visibility or detector performance.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
