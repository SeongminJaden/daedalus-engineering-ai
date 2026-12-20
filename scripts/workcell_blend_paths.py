"""Evaluate all twenty targets on both continuous reference chord paths."""
import argparse
import json
from pathlib import Path

from scripts.workcell_edge_blend import ROOT, sweep
from scripts.workcell_frame_yaw import registration
from scripts.workcell_tray_replay import TARGETS


def study(visual, *, candidate=False):
    raw = (ROOT/"complex-workcell-001.glb").read_bytes()
    frame = registration(visual,candidate)
    groups = [str(g) for g,*_ in frame.trays]
    records = [dict(tray=g,chord_limit_um=d) for d in (0,5,10,15,20) for g in groups]
    cases = []
    for scene,data in (("source",raw),("visual",visual)):
        for weight,rows,_ in sweep(raw,data,records,candidate or scene=="source"):
            for start in range(0,len(records),len(groups)):
                block = rows[start:start+len(groups)]
                for entries in zip(*block,strict=True):
                    gaps = {g:r["margins_um"] for g,r in zip(groups,entries,strict=True)}
                    flat = [v for values in gaps.values() for v in values]
                    cases.append(dict(scene=scene,edge_weight=weight,limit_um=records[start]["chord_limit_um"],
                                      radius_um=entries[0]["radius_um"],clear=sum(x>0 for x in flat),
                                      minimum_um=min(flat),margins_um=gaps))
    return dict(schema="daedalus.workcell_blend_paths.v1",source_sha256=frame.ref["source_sha256"],
                collision_sha256=frame.ref["collision_sha256"],visual_sha256=frame.digest,
                matches_web_400=frame.digest==frame.ref["visual_sha256"],target_order=list(TARGETS),
                diameter_mm=19.96,cases=cases,scope="All trays and targets without witness filtering. "
                "Each minimum spans either sign of continuous reference chord translation and bounded "
                "yaw from independent corrected marker and edge endpoint disks. Fixed tray datum.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
