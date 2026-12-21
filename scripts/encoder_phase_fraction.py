"""Integrate signed encoder count outcomes over one uniform clock phase."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.encoder_clock_margin import (ROOT, BEAM, SLOTS, TRAVEL_UM_US,
                                          continuous_count, integrated, openings, phase_counts)

PARENT = "37b8ac2d7b203bf1ddced0e7279678114770c01a475779446c7bbd3a04e29c8b"


def partition(visible, samples=128):
    if samples<=0 or samples%4:
        raise ValueError("An integer quarter pitch is required")
    edges = np.sort(np.concatenate((visible.ravel(),visible.ravel()+.25))%SLOTS)*samples
    gaps = np.diff(edges,append=edges[0]+samples*SLOTS)
    # Only edges that can share a clock interval can change the signed count.
    near = gaps<1
    cuts = np.unique(np.r_[0.,edges[near | np.roll(near,1)]%1,1.])
    totals = {}
    intervals = []
    for lo,hi in zip(cuts[:-1],cuts[1:],strict=True):
        phase = (lo+hi)/2
        count, = phase_counts(visible,samples,offsets=[phase])
        totals[count] = totals.get(count,0.) + float(hi-lo)
        if intervals and intervals[-1]["count"]==int(count):
            intervals[-1]["end"] = float(hi)
        else:
            intervals.append(dict(start=float(lo),end=float(hi),count=int(count)))
    return dict(intervals=intervals,fraction_by_count=totals,
                deficit_fraction=sum(v for k,v in totals.items() if int(k)<4*SLOTS))


def study(export):
    def checked(path,digest):
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:
            raise ValueError("Unexpected archive or scene")
        return raw
    clock = json.loads(checked(ROOT/"encoder-web-615-clock.json",PARENT))
    beam = json.loads(checked(ROOT/"encoder-web-615-beam.json",BEAM))
    rows = []
    for key,path in (("source",ROOT/"encoder-disk-001.glb"),("job_615",export)):
        checked(path,beam[key]["sha256"])
        arcs = openings(trimesh.load_scene(path,process=False).to_mesh())
        for old in clock["results"][key]["checks"]:
            time = old["exposure_us"]
            visible,_ = integrated(arcs,120,TRAVEL_UM_US*round(time*100)/100)
            result = partition(visible)
            def at(phase):
                return next(i["count"] for i in result["intervals"] if i["start"]<=phase<i["end"])
            regular = [at((k+.5)/64) for k in range(64)]
            if (continuous_count(visible)!=old["continuous"] or at(old["pair_offset"])!=old["pair_count"]
                    or {str(n):regular.count(n) for n in set(regular)}!=old["signed_counts"]):
                raise ValueError("Archived clock check changed")
            rows.append(dict(scene=key,exposure_us=time,**result))
    return dict(schema="daedalus.encoder_phase_fraction.v1",parent_sha256=PARENT,rows=rows,
                scope="6000 rpm, 120 µm uniform beam, 128 samples per pitch. Uniform initial clock "
                      "phase in one sample, constant over a turn. Boundary ties have zero measure.")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
