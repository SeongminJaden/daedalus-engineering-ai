"""Apply the pin tolerance screen after both APP cloud receipts are bound."""
import argparse
import json
from pathlib import Path

from scripts import compare_complex_bore_return as bore
from scripts import review_app_bound_workcell_pair as app
from scripts import screen_workcell_pin_tolerance as tolerance
from scripts.draft_workcell_pin_tolerance import witness


def review(bundle, receipts, clouds, outputs, settings, build, as_of, bounds):
    tolerance.bound(None, *bounds)
    bound = app.review(bundle, receipts, clouds, outputs, settings, build, as_of)
    result = dict(schema="daedalus.app_pin_tolerance.v1", status="review_required",
                  blockers=bound["blockers"], measurement=None, spending_authorized=False,
                  evidence_authenticity_verified=False)
    if bound["status"] != "declared_bound":
        return result
    row, = (r for r in receipts if r["file"] == bore.SOURCE)
    measurement = bore.compare(outputs[bore.SOURCE])
    if (measurement["source_sha256"] != row["source_sha256"]
            or measurement["candidate_sha256"] != row["output_sha256"]):
        raise ValueError("Changed APP bore evidence")
    result.update(status="declared_bound", run_id=row["run_id"], cloud_run_id=row["cloud_run_id"],
                  settings_sha256=row["settings_sha256"], source_sha256=row["source_sha256"],
                  output_sha256=row["output_sha256"], cloud_receipt_sha256=row["cloud_receipt_sha256"],
                  measurement=tolerance.screen(measurement, *bounds), witness=witness(measurement, bounds))
    return result


def draft(packet):
    if packet.get("schema") != "daedalus.app_pin_tolerance.v1" or packet.get("status") != "declared_bound":
        raise ValueError("Declared bound APP review required")
    w = packet.get("witness")
    if w is None:
        return None
    if not (w["source_lower_um"] > 0 and w["candidate_lower_um"] <= 0):
        raise ValueError("Invalid margin witness")
    return dict(schema="daedalus.app_pin_tolerance_draft.v1", status="local_draft",
                run_id=packet["run_id"], cloud_run_id=packet["cloud_run_id"],
                cloud_receipt_sha256=packet["cloud_receipt_sha256"],
                settings_sha256=packet["settings_sha256"], source_sha256=packet["source_sha256"],
                output_sha256=packet["output_sha256"], bounds_um=packet["measurement"]["bounds_um"], witness=w,
                instruction="Verify the declared cloud and APP receipts and repeat the fixed-axis section "
                            "check. The radial bounds are assumptions, not measured interference. "
                            "Check existing reports before submitting.", submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "receipts", "cloud_files", "outputs", "settings"):
        p.add_argument(name, type=Path)
    p.add_argument("--build", required=True)
    p.add_argument("--plan-as-of", required=True)
    p.add_argument("--bounds-um", nargs=3, type=float, required=True)
    p.add_argument("--draft", action="store_true")
    a = p.parse_args()

    def files(path):
        return {k: (path.parent / v).read_bytes() for k, v in json.loads(path.read_bytes()).items()}

    result = review(json.loads(a.bundle.read_bytes()), json.loads(a.receipts.read_bytes()), files(a.cloud_files),
                    files(a.outputs), a.settings.read_bytes(), a.build, a.plan_as_of, a.bounds_um)
    if a.draft and result["status"] == "declared_bound":
        result = draft(result)
    print(json.dumps(result, indent=2, allow_nan=False))
