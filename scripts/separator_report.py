"""Rebuild the cable guide evidence note from pinned records or replay a study."""
import argparse
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path

DATA = Path(__file__).resolve().parents[1]/"docs/physical_ai"
WEB = ("guide","envelope","intervals","phase","probes")
LOCAL = ("probe_transfer","probe_budget","probe_error","probe_shift","probe_grid")
EXPORT = "89ed5d99dfe970c26dd88b38ea7765fd3dc024348ec39515360fcddfe9d5b7b1"
DIGESTS = {
    "guide": "049ddabf229a3b58ff33b735e5acdf70bad3f41299fada452048f19dc1adafda",
    "envelope": "9f43679cd3eae9906df2f217aceb3c1f38efbc9917838c68230b27f15259d468",
    "intervals": "c7aeab6a7c5bf3d717c44089fee22d7248137023bf281651081b8fab885042de",
    "phase": "36a4967badd45c8406e13c317612fa4db24c567a130bb0c2f083852dcc9fbd4f",
    "probes": "81a806b82b135c01c61621d2be3f3b03e21f72f39486d9617824b8e798d16f28",
    "probe_transfer": "5ea81022bc4754f797880887e6ae8b101e8f8874006cd36aedaf63699cf04d21",
    "probe_budget": "ef1d39020c60e82523c63c002af376d6e7cce0dc36ecafb5bd8efb2302dc5a86",
    "probe_error": "b1c5239828427689314db3e02bd90858c0eaf17386f6357f65ced9b7a6fc3157",
    "probe_shift": "279713e43b82586fca43f196a66318db404bc206f3f9807c038cb6a31fc89149",
    "probe_grid": "5ac627d53be560efb1d5b14b3bb7cdfa7543efb943c09bc8d37f8976c099b254"
}


def filename(key):
    return "separator-"+key.replace("_","-")+("-web-400" if key in WEB else "")+"-v1.json"


def records(data=DATA):
    result = {}
    for key,digest in DIGESTS.items():
        raw = (data/filename(key)).read_bytes()
        if sha256(raw).hexdigest()!=digest:
            raise ValueError("Changed record "+key)
        result[key]=json.loads(raw)
    if {result[k]["candidate_sha256"] for k in WEB}!={EXPORT}:
        raise ValueError("Mixed exports")
    return result


def verify(rows,export=None):
    if export is not None and sha256(export).hexdigest()!=EXPORT:
        raise ValueError("Expected the archived WEB 400 export")
    for key in LOCAL if export is None else WEB:
        study=import_module("scripts.separator_"+key).study
        value=study() if export is None else study(export)
        if json.loads(json.dumps(value,allow_nan=False))!=rows[key]:
            raise ValueError("Replay mismatch in "+key)


def render(r):
    g,e,i,p,probes=(r[k] for k in WEB)
    transfer,budget,error,shift,grid=(r[k] for k in LOCAL)
    gap=i["opening_mm"]
    (a,b),=i["interior_union_mm"]
    phase,=(x for x in p["cases"] if x["opening_mm"]==gap)
    pitch,=(x for x in phase["grids"] if x["pitch_mm"]==10)
    rounded=grid["plans"][-1]
    links="\n".join(f"| [{key.replace('_',' ')}]({filename(key)}) | {'Archived export' if key in WEB else 'Local control'} |" for key in WEB+LOCAL)
    return f"""# A missed cable obstruction in an optimized workcell

## Archived WEB 400 export

The synthetic workcell returned on 11 December 2026 contains four jacket meshes used here. The inspection uses fixed Z planes around each source centerline. A hypothetical {gap:.2f} mm opening appears clear at all {len(g['stations_m'])} sampled X positions per jacket. Triangle clipping finds interference on cable 1 between X = {a:.3f} and {b:.3f} mm.

| Coverage | Minimum fixed opening (mm) |
|---|---:|
| Sampled sections | {g['fixed_required_mm']:.6f} |
| Continuous interior, X = 10–1140 mm | {e['interior']['fixed_required_mm']:.6f} |
| Including both ends | {e['entire_mesh']['fixed_required_mm']:.6f} |

A periodic 10 mm grid misses the interior obstruction for {pitch['false_clear_fraction']:.2%} of offsets. Selecting eight planes at the extrema of this same export recovers the continuous interior requirement of {probes['rows'][1]['required_mm']:.6f} mm. That selection requires access to the whole mesh.

## Local synthetic challenges

Reusing the eight export positions missed {transfer['misses']['web-400']} of {len(transfer['rows'])} shifted displacements. These fixtures have a wider obstruction than the archived export. For an assumed minimum width of {budget['minimum_width_mm']} mm over 1130 mm, the required number of interior planes depends on placement uncertainty.

| Placement model | Planes |
|---|---:|
| Exact positions | {budget['required_planes']} |
| Common ±1 mm shift, adjusted end gaps | {shift['plans'][1]['planes']} |
| Independent ±1 mm errors | {error['layout']['planes']} |
| Common and independent ±0.5 mm errors on a 10 mm grid | {rounded['planned']['planes']} |

The counts apply only to the stated width assumption. No desktop APP export, physical contact measurement or failure frequency is inferred.

## Reproduction

From the extracted evidence package run `python -m scripts.separator_report --verify-local`. With a local copy of the original returned file, run `python -m scripts.separator_report --verify-web returned.glb`. Both commands compare complete records before printing this note. The package omits the returned mesh.

Export SHA-256 `{EXPORT}`

| Record | Evidence |
|---|---|
{links}
"""


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument("--verify-local",action="store_true")
    mode.add_argument("--verify-web",type=Path)
    args=parser.parse_args()
    rows=records()
    if args.verify_local or args.verify_web:
        verify(rows,args.verify_web.read_bytes() if args.verify_web else None)
    print(render(rows),end="")
