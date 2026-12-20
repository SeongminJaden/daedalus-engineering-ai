"""Calibrate pitch residuals on alternating sections and check new midpoint planes."""
from hashlib import sha256
import json

from scripts.workcell_jacket_pitch import ROOT, DATA, sections

SOURCE = "71a03437f3658ded03a17d1eab21e9b403c40d0a82e8a662f875c06b89b28aa5"


def evaluate(calibration,check):
    a,b = ({row["x_mm"] for row in group} for group in (calibration,check))
    if not a or not b or a&b or len(a)!=len(calibration) or len(b)!=len(check):
        raise ValueError("Expected disjoint nonempty section sets without duplicates")
    limit = max(max(r["residual_mm"]) for r in calibration)
    misses = []
    for row in check:
        for i,value in enumerate(row["residual_mm"]):
            if value>limit:
                misses.append(dict(x_mm=row["x_mm"],first_cable=i,excess_mm=value-limit))
    return dict(calibration_sections=len(a),limit_mm=limit,check_sections=len(b),
                windows=sum(len(r["residual_mm"]) for r in check),misses=misses)


def study():
    raw = (DATA/"workcell-jacket-pitch-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Pitch archive changed")
    archive = json.loads(raw)
    result = dict(schema="daedalus.jacket_pitch_split.v1",job=400,source_sha256=SOURCE,
                  scope="Retrospective alternating section check and additional midpoint sections "
                        "on the same meshes. No guarantee between sampled planes.")
    for key,path in (("source",DATA/"complex-workcell-001.glb"),
                     ("export",ROOT/"artifacts/beta/complex-workcell-001/workcell_glb.low.glb")):
        old = archive[key]["sections"]
        if [r["x_mm"] for r in old]!=list(range(100,1051,5)):
            raise ValueError("Unexpected section grid")
        even,odd = old[::2],old[1::2]
        mid = sections(path,archive[key]["sha256"],[x+2.5 for x in range(100,1050,5)])
        result[key] = dict(sha256=mid["sha256"],even_to_odd=evaluate(even,odd),
                           odd_to_even=evaluate(odd,even),even_to_mid=evaluate(even,mid["sections"]),
                           full_to_mid=evaluate(old,mid["sections"]),
                           midpoint_max_mm=mid["max_residual_mm"],midpoint_x_mm=mid["worst_x_mm"],
                           midpoint_residuals_mm=[[r["x_mm"],*r["residual_mm"]] for r in mid["sections"]])
    return result


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
