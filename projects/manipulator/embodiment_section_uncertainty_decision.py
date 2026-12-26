"""Screen archived section designs under illustrative absolute peak-demand errors."""
import math

from . import embodiment_section_split_decision as prior

ARCHIVE = prior.DATA_PATH.with_name("embodiment-section-uncertainty-decision-v1.json")
SCENARIOS = {
    "point_control": (0., 0.),
    "moderate": (500., .05),
    "torque_sensitive": (500., .08),
    "wide": (3000., .10),
}


def interval(value, radius, cap):
    if not math.isfinite(radius) or radius < 0:
        raise ValueError("Radius must be finite and nonnegative")
    if value is None:
        return dict(lower=None, upper=None, upper_margin=None, condition="missing")
    low, high = max(0., value-radius), value+radius
    condition = "within" if high <= cap else "above" if low > cap else "straddles"
    return dict(lower=low, upper=high, upper_margin=cap-high, condition=condition)


def screen(rows, designs, fixture, radii):
    scores = prior.group(rows, designs, prior.BASE, fixture)
    for score in scores.values():
        bounds = {metric:interval(score["values"][metric], radius, prior.BASE[metric])
                  for metric,radius in zip(("stress_pa","requested_nm"),radii,strict=True)}
        if score["status"]=="ineligible":
            status="observed_failure"
        elif score["status"]=="unknown":
            status="missing_evidence"
        elif any(x["condition"]!="within" for x in bounds.values()):
            status="uncertain"
        else:
            status="robust_feasible"
        score.update(intervals=bounds, interval_status=status)
    return scores


def freeze(rows, designs, radii):
    scores = screen(rows,designs,"spacer",radii)
    eligible = [w for w,s in scores.items() if s["interval_status"]=="robust_feasible"]
    chosen = min(eligible,key=lambda w:(scores[w]["intervals"]["stress_pa"]["upper"],
                                        scores[w]["values"]["mass_kg"], w),default=None)
    body=dict(chosen_wall=chosen, eligible=sorted(eligible), scores=scores,
              radii=dict(stress_pa=radii[0],requested_nm=radii[1]), caps=prior.BASE,
              objective=["min_upper_stress_pa","min_mass_kg","wall_id"],
              source_role="design_selection", task_id=rows[0]["task_id"],
              development_sha256=prior.digest(sorted(rows,key=lambda r:r["episode_id"])))
    return dict(body=body,sha256=prior.digest(body))


def evaluate(receipt, rows, designs, fixture):
    body=receipt["body"]
    if prior.digest(body)!=receipt["sha256"] or fixture=="spacer":
        raise ValueError("Invalid receipt or transfer fixture")
    radii=body["radii"]
    scores=screen(rows,designs,fixture,(radii["stress_pa"],radii["requested_nm"]))
    chosen=body["chosen_wall"]
    return dict(role=prior.ROLES[fixture],receipt_sha256=receipt["sha256"],chosen_wall=chosen,
                selected_status=scores[chosen]["interval_status"] if chosen else "abstained",scores=scores)


def audit():
    data=prior.inputs(prior.DATA_PATH)
    dev=[r for r in data["episodes"] if r["role"]=="design_selection"]
    designs=data["designs"]
    decisions={name:freeze(dev,designs,radii) for name,radii in SCENARIOS.items()}
    if decisions["point_control"]["body"]["chosen_wall"]!=data["frozen_choice"]:
        raise ValueError("Zero uncertainty differs from spacer choice")
    transfers={}
    for fixture in ("manifold","shim_carrier"):
        rows=[r for r in data["episodes"] if r["fixture"]==fixture]
        transfers[fixture]={name:evaluate(receipt,rows,designs,fixture) for name,receipt in decisions.items()}
    return dict(schema="daedalus.embodiment.section_uncertainty_decision.v1", dataset_sha256=prior.DATA_SHA,
                policy_sha256=data["policy_sha256"], source_decision_sha256=data["development_receipt_sha256"],
                interpretation="Illustrative symmetric error boxes on simulated peak demands; no measured error distribution.",
                development=decisions, transfer=transfers)


if __name__=="__main__":
    print(prior.encoded(audit()),end="")
