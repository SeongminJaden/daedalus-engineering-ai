"""Screen fit only after binding both declared closed APP sessions."""
import argparse
import json
from pathlib import Path

from scripts.review_app_bound_workcell_pair import review as bind_pair
from scripts.screen_app_workcell_fit import screen
from scripts.check_workcell_source_collision import collisions


def review(bundle, receipts, clouds, outputs, settings, build, as_of, max_delta_um):
    conflicts = collisions(outputs)
    if conflicts:
        return dict(schema="daedalus.app_bound_workcell_fit.v1", status="review_required",
                    blockers=["cross_source_output_identity"], conflicts=conflicts, fit=None,
                    spending_authorized=False, evidence_authenticity_verified=False)
    bound = bind_pair(bundle, receipts, clouds, outputs, settings, build, as_of)
    result = dict(schema="daedalus.app_bound_workcell_fit.v1", status="review_required",
                  blockers=bound["blockers"], fit=None, spending_authorized=False,
                  evidence_authenticity_verified=False)
    if bound["status"] != "declared_bound":
        return result
    fit = screen(bound, max_delta_um)
    result.update(status=fit["status"], fit=fit)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "receipts", "cloud_files", "outputs", "settings"):
        p.add_argument(name, type=Path)
    p.add_argument("--build", required=True)
    p.add_argument("--plan-as-of", required=True)
    p.add_argument("--max-delta-um", type=float, required=True)
    args = p.parse_args()

    def files(path):
        return {k: (path.parent / v).read_bytes() for k, v in json.loads(path.read_bytes()).items()}

    result = review(json.loads(args.bundle.read_bytes()), json.loads(args.receipts.read_bytes()),
                    files(args.cloud_files), files(args.outputs), args.settings.read_bytes(),
                    args.build, args.plan_as_of, args.max_delta_um)
    print(json.dumps(result, indent=2, allow_nan=False))
