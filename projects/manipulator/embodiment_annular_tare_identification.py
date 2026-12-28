"""Condition a simulated sensor choice on an independent bounded-error preload reading."""
import argparse
import json
from decimal import Decimal, InvalidOperation
from fractions import Fraction

from . import embodiment_annular_tare_selection as selector


def decimal_nm(value):
    try:
        result = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("Expected a finite preload or error in N·m") from error
    if not result.is_finite():
        raise ValueError("Expected a finite preload or error in N·m")
    return result


def decision(reading_nm, error_nm, bias_lower="-.020", bias_upper=".020", *, root=selector.dataset.w.io.ROOT):
    reading, error = map(decimal_nm, (reading_nm, error_nm))
    if error < 0:
        raise ValueError("Absolute measurement error must be nonnegative")
    panel = selector.dataset.w.io.read(root, *selector.SOURCE)
    nominal = Decimal(str(panel["nominal_spring"][0]))
    preloads = {}
    for row in panel["pairs"]:
        preload = nominal * Decimal(str(row["factors"][0]))
        if preloads.setdefault(row["build"], preload) != preload:
            raise ValueError("Inconsistent build preload")
    if set(preloads) != set(selector.BUILDS):
        raise ValueError("Incomplete build roster")
    # Exact rational differences preserve which side of a closed tolerance boundary a reading occupies.
    possible = sorted(name for name, preload in preloads.items()
                      if abs(Fraction(reading) - Fraction(preload)) <= Fraction(error))
    fixed = selector.select(bias_lower, bias_upper, root=root)
    conditioned = selector.select(bias_lower, bias_upper, possible, root=root) if possible else None
    return dict(schema="daedalus.annular-tare-identification.v1", source=fixed["source"],
                split=fixed["split"], group=fixed["scope"], start_sha256=fixed["start_sha256"],
                reading_nm=str(reading), absolute_error_bound_nm=str(error),
                registered_preloads_nm={name: str(v) for name, v in sorted(preloads.items())},
                compatible_builds=possible, bias_interval_nm=fixed["interval_nm"],
                status=("unsupported_observation" if not possible else "identified" if len(possible)==1 else "ambiguous"),
                selected_step_nm=conditioned["selected_step_nm"] if conditioned else None,
                fixed_without_observation=fixed, conditioned=conditioned,
                scope="Independent auxiliary observation of zero-angle spring preload with a declared inclusive "
                      "absolute error bound. It informs design selection only. Stationary tare bias retains its "
                      "entire requested interval. No observation likelihood or hardware accuracy is inferred.")


def demo():
    return {name: decision(reading, error) for name, reading, error in (
        ("unique_low", ".310", ".012"), ("unique_high", ".330", ".012"),
        ("touching_ranges", ".320", ".016"), ("overlap_lower", ".316", ".020"),
        ("overlap_upper", ".324", ".020"), ("outside_both", ".360", ".012"))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--observation", nargs=2, metavar=("READING_NM", "ERROR_NM"))
    parser.add_argument("--bias-interval", nargs=2, metavar=("LOWER_NM", "UPPER_NM"))
    args = parser.parse_args()
    if not args.observation and args.bias_interval:
        parser.error("--bias-interval requires --observation")
    try:
        result = decision(*args.observation, *(args.bias_interval or ())) if args.observation else demo()
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
