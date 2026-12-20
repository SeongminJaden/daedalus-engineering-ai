"""Build or replay a portable, offline WEB 400 separator comparison."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT/"docs/physical_ai"
MODULES = """separator_evidence separator_frame separator_sampling separator_slot separator_guide separator_envelope separator_intervals separator_phase separator_probes separator_probe_transfer separator_probe_budget separator_probe_error separator_probe_shift separator_probe_grid separator_report isolate_jacket_separator bound_workcell_cable_distance
workcell_stereo workcell_stereo_patch workcell_stereo_grid workcell_jacket_angle
workcell_jacket_redesign workcell_jacket_witness workcell_jacket_blades workcell_jacket_span
workcell_jacket_pitch jacket_separator_camera jacket_separator_polygon jacket_separator_fusion
jacket_separator_occlusion jacket_separator_transfer""".split()
FILES = """complex-workcell-001.glb jacket-separator-001.glb jacket-separator-001.json
workcell-jacket-angle-v1.json workcell-jacket-grid-v1.json workcell-jacket-tolerance-v1.json
workcell-jacket-redesign-v1.json jacket-separator-position-v1.json jacket-separator-position-32-v1.json
jacket-separator-polygon-v1.json jacket-separator-fusion-v1.json jacket-separator-occlusion-v1.json
jacket-separator-transfer-v1.json separator-probes-web-400-v1.json separator-probes-control-v1.json
separator-intervals-control-v1.json separator-phase-web-400-v1.json""".split()


def package():
    from scripts.separator_report import DIGESTS, filename, records, render
    entries = {f"scripts/{m}.py":(ROOT/f"scripts/{m}.py").read_bytes() for m in MODULES}
    entries.update({f"docs/physical_ai/{name}":(DATA/name).read_bytes() for name in FILES})
    entries.update({f"docs/physical_ai/{filename(k)}":(DATA/filename(k)).read_bytes() for k in DIGESTS})
    entries["docs/physical_ai/separator-report.md"] = render(records()).encode()
    entries["scripts/__init__.py"] = b""
    entries["LICENSE"] = (ROOT/"LICENSE").read_bytes()
    guide = DATA/"separator-evidence.md"
    entries["README.md"] = (guide if guide.exists() else ROOT/"README.md").read_bytes()
    entries["README.md"] = entries["README.md"].replace(b"](separator-report.md)",b"](docs/physical_ai/separator-report.md)")
    entries["requirements.txt"] = b"numpy==2.5.5\ntrimesh==5.2.2\nscipy==1.18.1\nPillow==13.0.0\n"
    entries["SHA256SUMS"] = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name,data in sorted(entries.items())).encode()
    buf = BytesIO()
    with ZipFile(buf,"w") as archive:
        for name,data in sorted(entries.items()):
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644<<16
            archive.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    return buf.getvalue()


def check_files():
    for line in (ROOT/"SHA256SUMS").read_text().splitlines():
        expected,name = line.split("  ",1)
        if sha256((ROOT/name).read_bytes()).hexdigest()!=expected:
            raise ValueError(f"Changed evidence file {name}")


def summarize(blades,pose,obstruction,transfer):
    views = (pose,obstruction,transfer)
    if any(v["candidate_sha256"]!=blades["comparison_sha256"] for v in views):
        raise ValueError("Different candidate digests")
    return dict(blades_um={str(r["width_um"]):r["status"] for r in blades["rows"]},
                gap12_alerts=[v["summary"]["candidate_alerts"] for v in pose["views"]],
                gap12_at_one_px2=[next(r["candidate_alerts"] for r in v["results"] if r["budget_px2"]==1)
                                  for v in obstruction["views"]],
                gap45_clear=[v["candidate"]["clear_alerts"] for v in transfer["views"]],
                gap45_at_four_px2=[v["candidate"]["obstructed_alerts"] for v in transfer["views"]])


def replay(candidate=None):
    from scripts.separator_frame import check_frame
    from scripts import workcell_jacket_redesign, jacket_separator_fusion, jacket_separator_occlusion, jacket_separator_transfer
    def load(name):
        return json.loads((DATA/f"{name}-v1.json").read_bytes())
    reference = [load(name) for name in ("workcell-jacket-redesign","jacket-separator-fusion",
                                         "jacket-separator-occlusion","jacket-separator-transfer")]
    expected = summarize(*reference)
    path = DATA/"jacket-separator-001.glb" if candidate is None else candidate
    blob = path.read_bytes()
    digest = sha256(blob).hexdigest()
    frame = check_frame(blob)
    modules = (workcell_jacket_redesign,jacket_separator_fusion,jacket_separator_occlusion,jacket_separator_transfer)
    reports = [m.study(path) for m in modules]
    actual = summarize(*reports)
    if reports[0]["comparison_sha256"]!=digest:
        raise ValueError("Candidate changed during replay")
    if candidate is None:
        if set(actual["blades_um"].values())!={"clear_at_base"} or actual["gap45_at_four_px2"]!=[0,0]:
            raise ValueError("Unexpected source control")
    archived = digest==reference[0]["comparison_sha256"]
    if archived and actual!=expected:
        raise ValueError("Archived decision mismatch")
    return dict(schema="daedalus.separator_evidence.v1",candidate_sha256=digest,
                input_kind="source_control" if candidate is None else "archived_export" if archived else "local",
                frame=frame,measured=actual,archived_web_400=expected)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--build",type=Path)
    group.add_argument("--candidate",type=Path)
    group.add_argument("--diagnose",type=Path,help="Report offsets without scoring or correcting the GLB")
    group.add_argument("--sample",type=Path,help="Compare sparse and dense world-frame sections")
    group.add_argument("--slot",type=Path,help="Compare sampled Z widths against centered openings")
    group.add_argument("--guide",type=Path,help="Compare centered and fixed guide clearance")
    group.add_argument("--envelope",type=Path,help="Measure continuous fixed guide bounds")
    group.add_argument("--intervals",type=Path,help="Locate excess height along the fixed 6.40 mm guide")
    group.add_argument("--phase",type=Path,help="Measure fixed guide misses across sampling offsets")
    group.add_argument("--probes",type=Path,help="Compare eight uniform and mesh-informed inspection planes")
    args = parser.parse_args()
    if args.build:
        blob = package()
        with args.build.open("xb") as stream:
            stream.write(blob)
        print(sha256(blob).hexdigest())
    else:
        if (ROOT/"SHA256SUMS").exists():
            check_files()
        if args.probes:
            from scripts.separator_probes import study
            result = study(args.probes.read_bytes())
        elif args.phase:
            from scripts.separator_phase import study
            result = study(args.phase.read_bytes())
        elif args.intervals:
            from scripts.separator_intervals import study
            result = study(args.intervals.read_bytes())
        elif args.envelope:
            from scripts.separator_envelope import study
            result = study(args.envelope.read_bytes())
        elif args.guide:
            from scripts.separator_guide import study
            result = study(args.guide.read_bytes())
        elif args.slot:
            from scripts.separator_slot import study
            result = study(args.slot.read_bytes())
        elif args.sample:
            from scripts.separator_sampling import sample
            result = sample(args.sample.read_bytes())
        elif args.diagnose:
            from scripts.separator_frame import diagnose
            result = diagnose(args.diagnose.read_bytes())
        else:
            result = replay(args.candidate)
        print(json.dumps(result,indent=2,allow_nan=False))
