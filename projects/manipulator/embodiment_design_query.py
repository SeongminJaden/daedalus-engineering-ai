"""Query the four frozen v1 designs against inclusive user-specified design limits."""
import argparse
import json
import math

from .embodiment_design_benchmark import ref

BENCHMARK_SHA = "b42d0d1dcf6e1347006708ed38fe5dadb844650683060d7ac80665a83aa8393b"


def benchmark():
    return ref.frozen("embodiment-design-benchmark-v1.json", BENCHMARK_SHA)


def query(*, mass_cap_kg=None, stiffness_cap_nm_rad=None, tracking_cap_m=None):
    limits = dict(forearm_mass_kg=mass_cap_kg, nominal_stiffness_nm_rad=stiffness_cap_nm_rad,
                  worst_transfer_rms_m=tracking_cap_m)
    for key, value in limits.items():
        if value is not None and (not math.isfinite(value) or value < 0):
            raise ValueError(f"{key} limit must be finite and nonnegative")
    data = benchmark()
    rows = []
    for design in data["designs"]:
        name = design["design_id"]
        cases = [r for r in data["records"] if r["design_id"] == name]
        if len(cases) != 12 or len({r["condition_id"] for r in cases}) != 12 or any(r["status"] != "verified" for r in cases):
            raise ValueError(f"Incomplete v1 qualification for {name}")
        worst = max(r["transfer_rms_m"] for r in cases)
        values = dict(forearm_mass_kg=design["forearm_mass_kg"], nominal_stiffness_nm_rad=design["nominal_stiffness_nm_rad"],
                      worst_transfer_rms_m=worst)
        margins = {k:cap-values[k] for k,cap in limits.items() if cap is not None}
        violated = [k for k,v in margins.items() if v < 0]
        rows.append(dict(design_id=name, actual=values, headroom=margins, violated_constraints=violated,
                         binding_constraints=[k for k,v in margins.items() if v == 0],
                         worst_tracking_conditions=[r["condition_id"] for r in cases if r["transfer_rms_m"] == worst],
                         qualifies=not violated))
    passing = sorted((r for r in rows if r["qualifies"]),key=lambda r:(r["actual"]["worst_transfer_rms_m"],r["design_id"]))
    return dict(schema="daedalus.embodiment_design_query.v1",benchmark_sha256=BENCHMARK_SHA,split="development",limits=limits,
                status="feasible" if passing else "infeasible_among_four_designs",candidates=rows,
                qualifying_designs=[r["design_id"] for r in passing],
                selected=[r["design_id"] for r in passing if r["actual"]["worst_transfer_rms_m"] == passing[0]["actual"]["worst_transfer_rms_m"]],
                scope="Every supplied cap is inclusive. Signed headroom uses the units of its constraint. "
                      "Binding constraints equal their caps; violated constraints exceed them. "
                      "Tracking is the worst transfer position RMS over twelve synthetic development conditions.")


def reference_queries():
    scenarios=[]
    for sc in benchmark()["scenarios"]:
        result=query(mass_cap_kg=sc["mass_cap_kg"],stiffness_cap_nm_rad=sc["nominal_stiffness_cap_nm_rad"])
        if result["selected"] != sc["joint"]["selected"]:
            raise ValueError("Reference selection mismatch")
        scenarios.append(result)
    return dict(schema="daedalus.embodiment_design_query_examples.v1",benchmark_sha256=BENCHMARK_SHA,
                reference_scenarios=scenarios,tracking_examples=[
                    query(mass_cap_kg=.81,stiffness_cap_nm_rad=2050000,tracking_cap_m=cap) for cap in (.00842,.00841)])


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mass-cap-kg",type=float)
    parser.add_argument("--stiffness-cap-nm-rad",type=float)
    parser.add_argument("--tracking-cap-m",type=float,help="Maximum worst transfer position RMS in metres")
    parser.add_argument("--reference-scenarios",action="store_true",help="Replay the eight original scenarios and two tracking examples")
    a=parser.parse_args()
    if a.reference_scenarios and any(v is not None for v in (a.mass_cap_kg,a.stiffness_cap_nm_rad,a.tracking_cap_m)):
        parser.error("Use reference scenarios alone or supply custom caps")
    try:
        output=reference_queries() if a.reference_scenarios else query(mass_cap_kg=a.mass_cap_kg,
            stiffness_cap_nm_rad=a.stiffness_cap_nm_rad,tracking_cap_m=a.tracking_cap_m)
        print(json.dumps(output,indent=2,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))
