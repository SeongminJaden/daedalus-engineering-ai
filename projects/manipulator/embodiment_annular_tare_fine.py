"""Evaluate a finite stationary tare interval on two registered spring builds."""
import argparse
import hashlib
import json
from decimal import Decimal
from pathlib import Path

from . import embodiment_annular_tare_transfer as transfer

witness = transfer.witness
STEP = Decimal(".002")
SOURCE = ("embodiment-annular-tare-transfer-v1.json",
          "13d8e5707a7089938416f43de89cd788f0ef5662287259711b081e87938e3793")


def register(nominal, factors):
    preload = Decimal(str(nominal[0])) * Decimal(str(factors[0]))
    cells = transfer.sensor.partition(preload, STEP)
    estimates = sorted({cell["estimate_nm"] for cell in cells})
    return dict(factors=factors, preload_nm=str(preload), stationary_bias_cells=cells,
                estimates_nm=estimates, cases={})


def encode(obj):
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def checkpoint(folder, case):
    path = folder / ("annular-fine-" + case["build"] + "-" + case["estimate_nm"] + ".json")
    data = encode(case)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)
    return hashlib.sha256(data).hexdigest()


def report(root=witness.io.ROOT, folder=None):
    refs = (SOURCE, transfer.SOURCE, witness.drift.REPEAT, witness.drift.RESOLUTION,
            witness.route.prior.previous.returning.ARC, witness.repeat.returning.accounting.RETURN)
    other, original, old, res, ring, ret = [witness.io.read(root, *ref) for ref in refs]
    common = ("design", "nominal_spring", "start_sha256", "limits", "caps", "arc_cap_m", "shoulder_rms_cap_nm")
    if (any(other["sources"][n] != h for n, h in refs[1:])
            or any(original[key] != other[key] for key in common)
            or original["build_factors"] != [1.05, .95] or other["plant_factors"] != [.95, 1.05]):
        raise ValueError("Incompatible prior builds or task")
    builds = {key: register(old["nominal_spring"], factors) for key, factors in
              (("high_preload", original["build_factors"]), ("low_preload", other["plant_factors"]))}
    sources = dict(refs)
    for name, build in builds.items():
        for estimate in build["estimates_nm"]:
            result, extra = witness.replay(old, res, ring, ret, build["factors"], float(estimate))
            sources.update(extra)
            case = dict(build=name, factors=build["factors"], estimate_nm=estimate,
                        start_sha256=original["start_sha256"], sources=dict(sources), result=result)
            digest = checkpoint(folder, case) if folder else hashlib.sha256(encode(case)).hexdigest()
            build["cases"][estimate] = dict(result=result, checkpoint_sha256=digest)
        build["all_pass"] = all(case["result"]["passed"] for case in build["cases"].values())
    return dict(schema="daedalus.annular-tare-fine.v1", sources=sources, builds=builds,
                **{k: original[k] for k in common}, step_nm=str(STEP), bias_range_nm=other["bias_range_nm"],
                all_pass=all(b["all_pass"] for b in builds.values()), payload_kg=ret["payload_kg"],
                scope="Two simulated builds on one task and start. Bias is stationary during each tare pair. "
                      "Every signed quantization boundary and intervening interval is included. "
                      "The controller receives measured preload and uses nominal stiffness.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint-dir", type=Path, help="Existing directory for individual case reports")
    args = parser.parse_args()
    if args.checkpoint_dir is not None and not args.checkpoint_dir.is_dir():
        parser.error("--checkpoint-dir must be an existing directory")
    print(encode(report(folder=args.checkpoint_dir)).decode(), end="")
