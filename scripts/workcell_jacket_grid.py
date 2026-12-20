"""Transfer WEB 400 blade commands with finite lateral positioning resolution."""
import argparse
from hashlib import sha256
from pathlib import Path
import json
from math import floor, isfinite

from scripts.workcell_jacket_tolerance import COMMON, DATA, WIDTH, evaluate

TOLERANCE_SHA = "1b110845f46364a16bf3f9638295374948e9a9d4cce86ff91679597f1a4e730a"


def quantize(center, radius, pitch, origin=0.):
    """Select the nearest grid point, breaking midpoint ties toward positive motion."""
    if not all(map(isfinite, (center, radius, pitch, origin))) or pitch <= 0:
        raise ValueError("Expected finite inputs and positive command pitch")
    command = origin + pitch * floor((center-origin)/pitch + .5)
    return dict(command_um=command, margin_um=radius-abs(command-center),
                worst_origin_margin_um=radius-pitch/2)


def study(candidate=None):
    raw = (DATA/"workcell-jacket-tolerance-v1.json").read_bytes()
    if sha256(raw).hexdigest() != TOLERANCE_SHA:
        raise ValueError("Tolerance archive changed")
    archive = json.loads(raw)
    if archive["width_mm"] != WIDTH or archive["common_error_mm"] != COMMON:
        raise ValueError("Blade setup changed")
    meshes = {key: archive[key]["bounds_mm"] for key in ("source", "export")}
    result = dict(schema="daedalus.jacket_grid.v1", job=400, tolerance_sha256=TOLERANCE_SHA,
                  scope="One command shared by both meshes for 2.54 mm blades with +/-2 um center "
                        "and +/-10 um common motion errors. Re-round after observing the grid origin.",
                  cases=[])
    if candidate is not None:
        from scripts.workcell_jacket_placement_band import placement
        digest = sha256(candidate.read_bytes()).hexdigest()
        gaps = placement(candidate, {"sha256": digest})(*archive["span_mm"])["independent"]
        if [g["first_cable"] for g in gaps] != [1, 4]:
            raise ValueError("Changed blade pair")
        meshes["candidate"] = [[g["shift_mm"]+s*g["max_width_mm"]/2 for s in (-1,1)] for g in gaps]
        del meshes["export"]
        result.pop("job")
        result.update(schema="daedalus.jacket_grid_candidate.v1", candidate_sha256=digest,
                      source_sha256=archive["source"]["sha256"], candidate_bounds_mm=meshes["candidate"])
    for width in (4, 6):
        optimal = {k: evaluate(b, .002, width/1000) for k,b in meshes.items()}
        lo = max(a for bounds in meshes.values() for a,b in bounds)
        hi = min(b for bounds in meshes.values() for a,b in bounds)
        center = 500*(lo+hi)
        radius = 500*(hi-lo-WIDTH)-width/2-2-1000*COMMON
        rows = []
        for pitch in (1, 2, 3, 5, 10):
            grid = quantize(center, radius, pitch)
            commands = {"joint": grid["command_um"]}
            for key,opt in optimal.items():
                commands[key] = quantize(1000*opt["shift_mm"],1000*opt["side_margin_mm"],pitch)["command_um"]
            margins = {k: {target: 1000*evaluate(bounds,.002,width/1000,command=x/1000)["corner_min_mm"]
                           for target,bounds in meshes.items()} for k,x in commands.items()}
            if abs(min(margins["joint"].values())-grid["margin_um"]) > 1e-9:
                raise ValueError("Joint grid margin disagrees with corner enumeration")
            rows.append(dict(pitch_um=pitch,zero_origin_commands_um=commands,side_margins_um=margins,
                             worst_origin_margin_um=grid["worst_origin_margin_um"]))
        result["cases"].append(dict(full_width_error_um=width,center_um=center,
                                    continuous_margin_um=radius,rows=rows))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, help="Replace WEB export with a local workcell GLB")
    print(json.dumps(study(parser.parse_args().candidate),indent=2,allow_nan=False))
