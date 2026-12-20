"""Complete the six wall-reading pairs across both development encoder origins."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_origin_extension import EFFECTIVE, NOMINAL, SOURCE, compare, ref, simulate

ORIGIN_SHA="d714b3439bee42fd7f112e98361adf36172701b82e3537e5f4f51b789c2a0596"
EXTENSION_SHA="a2ed193e5fac3ccd06501564f03d6b44bec8fccf293d01fac0b075d37f0c12ae"
MISSING=((6.10,6.08),(6.10,6.12))


def summarize(cases):
    summary={}
    for phase in ("zero","half"):
        metrics=[c[phase]["metrics"] for c in cases]
        times=[r["dwell"]["first_confirmed_s"] for r in metrics if r["dwell"]["ever_qualified"]]
        summary[phase]=dict(total=len(cases),support_pass_count=sum(c["ratings"][phase]["passes"] for c in cases),
                            dwell_pass_count=len(times),completed_count=sum(r["status"]=="completed" for r in metrics),
                            clips=sum(sum(r["clip_counts"]) for r in metrics),
                            latest_confirmed_s=max(times,default=None),
                            worst_terminal_m=max((r["terminal"]["position_norm_m"] for r in metrics if r["terminal"]), default=None),
                            minimum_stiffness_margin_nm_rad=min(c["ratings"][phase]["lower_margin_nm_rad"] for c in cases))
    return summary


def study():
    half=ref.frozen("embodiment-fixture-section-wall-pair-v1.json",SOURCE)
    first=ref.frozen("embodiment-fixture-section-wall-origin-v1.json",ORIGIN_SHA)
    second=ref.frozen("embodiment-fixture-section-origin-extension-v1.json",EXTENSION_SHA)
    controls={(c["actual_mm"],c["indicated_mm"]):c for c in half["cases"]}
    cases=[dict(actual_mm=first["actual_mm"],**c) for c in first["cases"]]+second["cases"]
    known={(c["actual_mm"],c["indicated_mm"]) for c in cases}
    if len(known)!=len(cases) or set(controls)-known!=set(MISSING) or not known<=set(controls):
        raise ValueError("Unexpected coverage in frozen controls")
    for c in cases:
        if c["half"]!=controls[c["actual_mm"],c["indicated_mm"]]:
            raise ValueError("Inconsistent archived half-origin control")
    with ProcessPoolExecutor(max_workers=2) as pool:
        for cell,row in zip(MISSING,pool.map(simulate,MISSING),strict=True):
            cases.append(dict(actual_mm=cell[0],**compare(row,controls[cell])))
    cases.sort(key=lambda c:(c["actual_mm"],c["indicated_mm"]))
    return dict(schema="daedalus.fixture_section_origin_matrix.v1",source_sha256=[SOURCE,ORIGIN_SHA,EXTENSION_SHA],
                task_id=half["task_id"],budget_m=half["budget_m"],nominal_stiffness_nm_rad=NOMINAL,
                stiffness_after_loss_nm_rad=EFFECTIVE,half_metrics_displacement_support_nm_rad=half["support_nm_rad"],
                zero_metrics_displacement_support_nm_rad=EFFECTIVE,new_zero_cells=MISSING,summary=summarize(cases),cases=cases,
                scope="Six discrete plant/reading pairs and two encoder origins on one synthetic task. "
                      "Both interval screens use the same 10% loss range; each displacement peak uses its labeled stiffness. "
                      "One-way sampled structural response, separate rigid dwell assessment.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
