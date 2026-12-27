"""Fixed-reference spring design under a symmetric relative rate perturbation."""
from . import embodiment_grating_spring_rate_choice as rate

SOURCE = ("embodiment-grating-spring-rate-choice-v1.json",
          "eb3ad08d1d6b39116bcea322dc1552822e61b1b8103664fc65a4079ca8879b9f")
MISMATCH = ("embodiment-grating-spring-mismatch-v1.json",
            "ddbfd945b2bb0bc993e5030b221848d5b2ea5f5d3e2b42d237d357bd1f0f6c67")


def robust_interval(rows, cap, fraction):
    if not 0 <= fraction < 1:
        raise ValueError("Expected fractional uncertainty in [0,1)")
    interval = rate.bounds(rows, cap)
    if interval is None:
        return None
    low = interval["min_n_m"] / (1 - fraction)
    high = interval["max_n_m"]
    if high is not None:
        high /= 1 + fraction
        if low > high:
            return None
    return dict(interval, min_n_m=low, max_n_m=high)


def demand(rows, stiffness):
    def witness(row):
        shoulder = row["shoulder_nm"] - stiffness * row["coefficient_m2"]
        return dict(id=row["id"], signed_shoulder_nm=shoulder,
                    peak_nm=max(row["other_nm"], abs(shoulder)))
    return max(map(witness, rows), key=lambda r: r["peak_nm"])


def audit():
    read = lambda source: rate.io.read(rate.io.choice.ROOT, source)
    parent, mismatch, holds = map(read, (SOURCE, MISMATCH, rate.HOLDS))
    rows = parent["inputs"]
    cap = parent["shoulder_limit_nm"]
    fraction = .05
    interval = robust_interval(rows, cap, fraction)
    if len(rows) != 134 or rate.bounds(rows, cap) != parent["interval"]:
        raise ValueError("Reference coverage or signed bounds changed")
    base = parent["selected"]["spec"]
    candidates = []
    for turns in range(rate.spring.SPRING["active_turns"], 0, -1):
        props = rate.spring.properties(dict(base, active_turns=turns))
        k = props["rate_n_m"]
        extremes = [demand(rows, k * f) for f in (1-fraction, 1+fraction)]
        worst = max(r["peak_nm"] for r in extremes)
        candidates.append(dict(turns=turns, properties=props, endpoint_witnesses=extremes,
                               minimum_required_cap_nm=worst, margin_nm=cap-worst,
                               passing=worst <= cap and parent["original_reference_gates_except_torque_pass"]))
    selected = next((c for c in candidates if c["passing"]), None)
    nominal = next(c for c in candidates if c["turns"] == base["active_turns"])
    return dict(schema="daedalus.grating_robust_rate.v1", sources=dict((SOURCE,MISMATCH,rate.HOLDS)),
                fraction=fraction, torque_cap_nm=cap, robust_nominal_interval_n_m=interval,
                reference_samples=len(rows), candidates=candidates, selected=selected,
                historical_24_turn_weak_closed_loop_peaks_nm=[c["run"]["peak_requested_nm"] for c in mismatch["cases"]],
                prior_nominal_worst_reference_nm=nominal["minimum_required_cap_nm"],
                remaining_mass_after_selected_active_wire_kg=(holds["total_added_mass_allowance_kg"] -
                    selected["properties"]["active_wire_mass_estimate_kg"] if selected else None),
                scope="Longest active body within the original 30-turn ceiling passing both rate endpoints. "
                      "Absolute signed residual is convex in rate at each fixed reference knot. "
                      "Inherited sampled structure/stock gates apply to original reference loads. "
                      "Integer counts are ideal spring-formula candidates only. Hook geometry, installed mass, "
                      "bracket loads, force rating, fatigue, tracking and changed-rate closed-loop gates are unassessed.")


if __name__ == "__main__":
    print(rate.io.choice.encoded(audit()), end="")
