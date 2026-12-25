"""Plan distinct APP source controls from pinned offline manifests. Never submits jobs."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
PINS = {"app-input-limits-v1.json":"2662711cba630704497fbdb26ac63403a0ae34a08a8ca5988837bf2dcde5e9e5",
        "app-input-payload-v1.json":"d904388df6b74179a46a892355bc390228d81cb5c3f7d9c099149530ba0c05fc"}
CASES = (
    ("smoke","conveyor-4.glb","Check basic scene import and export"),
    ("roller","conveyor-16.glb","Preserve roller spacing and height"),
    ("thin-wall","louver-16.glb","Preserve thin blade count and thickness"),
    ("access","bin-stack-16.glb","Preserve openings and connected access"),
    ("routing","cable-bundle-16.glb","Preserve strand order and separation"),
    ("inspection","inspection-grid-16.glb","Preserve inspection transitions"),
    ("color","color-target-16.glb","Preserve color ramp orientation"),
    ("stress-base","surface-128-512.glb","Establish low-load geometry and texture control"),
    ("stress-mesh","surface-768-512.glb","Isolate increased mesh detail"),
    ("stress-texture","surface-128-4096.glb","Isolate increased texture resolution"),
    ("stress-combined","surface-768-4096.glb","Check combined load after both isolated controls"),
)
REQUIRES = {"roller":("smoke",),"thin-wall":("smoke",),"access":("smoke",),
            "routing":("smoke",),"inspection":("smoke",),"color":("smoke",),
            "stress-mesh":("stress-base",),"stress-texture":("stress-base",),
            "stress-combined":("stress-mesh","stress-texture")}


def read_pinned(name):
    raw = (ROOT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PINS[name]:
        raise ValueError("Input manifest digest mismatch")
    return json.loads(raw)


def plan(payload_limit_bytes, completed_sha256=(), attested_sha256=()):
    if type(payload_limit_bytes) is not int or payload_limit_bytes <= 0:
        raise ValueError("Positive integer payload limit required")
    limits = {r["file"]:r for r in read_pinned("app-input-limits-v1.json")["cases"]}
    payloads = {r["file"]:r for r in read_pinned("app-input-payload-v1.json")["cases"]}
    completed, attested = set(completed_sha256), set(attested_sha256)
    if any(not isinstance(s,str) or len(s)!=64 or any(c not in "0123456789abcdef" for c in s) for s in completed | attested):
        raise ValueError("Expected lowercase SHA-256 digests")
    known = {r["sha256"] for r in limits.values()}
    if not attested <= known:
        raise ValueError("Unknown attested input")
    rows, eligible = [], set()
    for key,name,question in CASES:
        a,b = limits[name],payloads[name]
        if a["status"]!="verified" or a["sha256"]!=b["sha256"]:
            raise ValueError("Unverified or mismatched source")
        prerequisites = REQUIRES.get(key,())
        missing = [p for p in prerequisites if p not in eligible]
        status = ("attested_missing_prerequisites" if a["sha256"] in attested and missing else
                  "already_attested_complete" if a["sha256"] in attested else
                  "already_declared_complete" if a["sha256"] in completed else
                  "outside_reference_limits" if not a["below_reference_limits"] else
                  "outside_payload_screen" if b["hypothetical_payload_bytes"] > payload_limit_bytes else
                  "awaiting_prerequisites" if any(p not in eligible for p in prerequisites) else "candidate")
        # A candidate is only proposed. Only an explicitly declared prior completion unlocks a prerequisite.
        if a["sha256"] in attested and not missing:
            eligible.add(key)
        rows.append(dict(case_id=key,file=name,sha256=a["sha256"],question=question,
                         hypothetical_payload_bytes=b["hypothetical_payload_bytes"],status=status,
                         prerequisites=prerequisites,missing_prerequisites=missing))
    return dict(schema="daedalus.app_input_control_plan.v1",source_manifests=PINS,
                payload_limit_bytes=payload_limit_bytes,rows=rows,submission_authorized=False,
                scope="Offline source proposals only. Completion declarations are not service receipts. "
                      "Payload excludes runtime overhead and does not establish GPU eligibility.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload-limit-bytes",required=True,type=int)
    parser.add_argument("--completed-sha256",action="append",default=[])
    parser.add_argument("--verified-completion",type=Path,action="append",default=[],
                        help="Private manually verified APP receipt binding")
    args = parser.parse_args()
    from scripts.bind_app_control_completion import planned_completion
    attested = [planned_completion(json.loads(path.read_text())) for path in args.verified_completion]
    print(json.dumps(plan(args.payload_limit_bytes,args.completed_sha256,attested),indent=2))
