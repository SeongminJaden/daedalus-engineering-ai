"""Compare frozen station 01 controllers at three discrete wall readings."""
import json

from . import embodiment_wall_profile_bias as bias

NEGATIVE_SHA = "a4129d2b636dade93c9b021f4c81f6878db3910de9d57e4464bda4d1b22bfc1e"
POSITIVE_SHA = "99eafb9c89c5ae9960dfed8bae05bd7c83dcfe8f1027d8602e0bb5ab3f31d6ad"


def cell(error, trial, control):
    verdict = bias.prior.verdict(trial, control)
    rigid = trial["rigid"]
    complete = rigid["completed"] and trial["sample_count"] == 768
    support = trial["support"]
    reasons = []
    if not complete:
        reasons.append("incomplete_replay")
    if not verdict["mass_pass"]:
        reasons.append("manufactured_mass")
    if complete:
        if not rigid["dwell_pass"]:
            reasons.append("dwell")
        if rigid["clip_count"]:
            reasons.append("torque_clipping")
        if not verdict["tracking_pass"]:
            reasons.append("transfer_tracking")
        if not verdict["sampled_displacement_pass"]:
            reasons.append("sampled_displacement")
        if support is None:
            reasons.append("support_not_verified")
        elif support["status_at_common_rating"] != "verified":
            reasons.append(support["status_at_common_rating"])
    if bool(reasons) == verdict["all_pass"]:
        raise ValueError("Failure attribution disagrees with original verdict")
    peak = trial["common_support_peaks"].get("displacement_m")
    return dict(reading_error_um=error, indicated_mm=(5940+error)/1000, passed=verdict["all_pass"],
                failure_reasons=reasons, rigid=rigid, tracking_margin_m=verdict["tracking_margin_m"],
                peak_displacement_m=peak["displacement_m"] if complete and peak else None,
                effective_margin_nm_rad=support["effective_margin_nm_rad"] if complete and support else None)


def study():
    ref = bias.prior.ref
    matched = ref.frozen("embodiment-wall-profile-screen-v1.json", bias.upper.LOWER_SHA)
    control = ref.frozen("embodiment-wall-lower-endpoint-v1.json",bias.prior.CONTROL_SHA)
    signed = [ref.frozen(f"embodiment-wall-profile-bias-{name}-v1.json", digest)
              for name, digest in (("negative", NEGATIVE_SHA), ("positive", POSITIVE_SHA))]
    profiles = []
    for m, lo, hi in zip(matched["cases"], signed[0]["cases"], signed[1]["cases"], strict=True):
        if not lo["fractions"] == hi["fractions"] == m["profile"]["fractions"]:
            raise ValueError("Different controller schedules")
        cells = []
        for error, archive, row in ((-20,signed[0],lo),(0,matched,m),(20,signed[1],hi)):
            if archive["task_sha256"] != bias.prior.pilot.TASK_SHA or archive["velocity_phase"] != 0:
                raise ValueError("Different station or encoder origin")
            if error and (archive["reading_error_um"],archive["actual_wall_mm"],archive["indicated_wall_mm"]) != (error,5.94,(5940+error)/1000):
                raise ValueError("Unexpected physical or indicated wall")
            evidence = cell(error,row["trial"],control)
            if evidence["passed"] != row["verdict"]["all_pass"]:
                raise ValueError("Different archived outcome")
            cells.append(evidence)
        profiles.append(dict(fractions=lo["fractions"],cells=cells,all_three_pass=all(r["passed"] for r in cells)))
    return dict(schema="daedalus.wall_profile_bias_matrix.v1", split="development", task_id=bias.prior.pilot.TASK,
                task_sha256=bias.prior.pilot.TASK_SHA, velocity_phase=0., actual_wall_mm=5.94,
                tracking_cap_m=bias.prior.TRACKING_CAP,required_margin_nm_rad=bias.prior.pilot.FLOOR,
                displacement_limit_m=control["displacement_limit_m"], profiles=profiles,
                source_sha256=[NEGATIVE_SHA,bias.upper.LOWER_SHA,POSITIVE_SHA,bias.prior.CONTROL_SHA],
                scope="Three discrete readings at one station on one physical wall. Simulated rigid responses and sampled one-way beam estimates.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
