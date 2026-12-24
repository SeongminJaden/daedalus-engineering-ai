"""Export min/nominal/max STEP blanks from caller-supplied absolute bounds in mm.

Provide all four intervals (length X, height Y, width Z, uniform wall); equal
limits fix that dimension. All-min and all-max are joint dimensional corners.
No tolerances, probability model, mount, or qualification are supplied.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from core.design_genome.section import HollowRectangleSection
from . import embodiment_handoff_base_blank_cad as blank

MANIFEST_SHA = "ddcd9d4a3efa70c446752ae42e4d82b62834450a8db525bedcc461c71164e06b"
AXES = ("length_x", "height_y", "width_z", "wall")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def variants(nominal,bounds):
    if set(bounds)!=set(AXES):
        raise ValueError("Four absolute dimension bounds are required")
    for key in AXES:
        interval = bounds[key]
        if (not isinstance(interval,(tuple,list)) or len(interval)!=2 or
                any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in interval)):
            raise ValueError(f"Invalid positive finite bounds for {key}")
        if not interval[0]<=nominal[key]<=interval[1]:
            raise ValueError(f"Bounds for {key} must enclose nominal")
    if 2*bounds["wall"][1]>=min(bounds["height_y"][0],bounds["width_z"][0]):
        raise ValueError("Interval admits a closed cavity at maximum wall")
    return {"min":{k:bounds[k][0] for k in AXES},"nominal":nominal,"max":{k:bounds[k][1] for k in AXES}}


def measured_walls(path,kernel):
    body = blank.import_step(path,kernel)
    proximal = [list(v.center()) for v in body.vertices() if abs(v.center().X)<1e-6]
    if len(proximal)!=8:
        raise ValueError("Expected two proximal rectangular loops")
    result = {}
    for axis,key in ((1,"y"),(2,"z")):
        coords = sorted(float(p[axis]) for p in proximal)
        result[key+"_negative"] = coords[2]-coords[0]
        result[key+"_positive"] = coords[-1]-coords[-3]
    return result


def export(directory,bounds_mm):
    manifest = blank.OUTPUT/"manifest.json"
    if sha(manifest)!=MANIFEST_SHA:
        raise ValueError("Changed source manifest")
    src = json.loads(manifest.read_bytes())
    if src["design_sha256"]!=blank.DESIGN or sha(blank.OUTPUT/src["step_file"])!=src["step_sha256"]:
        raise ValueError("Changed source design or STEP")
    s = src["section_m"]
    nom = dict(length_x=1000*src["length_m"],height_y=1000*s["outer_height_m"],
               width_z=1000*s["outer_width_m"],wall=1000*s["wall_thickness_m"])
    settings = variants(nom,bounds_mm)
    directory = Path(directory).resolve()
    if directory==blank.OUTPUT.resolve() or blank.OUTPUT.resolve() in directory.parents:
        raise ValueError("Source blank directory is read-only")
    if directory.exists():
        raise FileExistsError("Output directory must be new")
    kernel = blank.require_kernel()
    if kernel.name!="build123d":
        raise ValueError("STEP validation requires build123d/OpenCascade")
    directory.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=directory.parent) as staging:
        output = Path(staging)/"verified"
        rows = {}
        for name,d in settings.items():
            length = d["length_x"]/1000
            section = HollowRectangleSection(outer_height_m=d["height_y"]/1000,outer_width_m=d["width_z"]/1000,
                                             wall_thickness_m=d["wall"]/1000)
            density = src["density_kg_m3"]
            mass = section.mass(length,density)
            path = output/(name+".step")
            blank.export_step(length,**section.model_dump(),path=path,density_kg_m3=density,analytic_mass_kg=mass,
                              mass_tolerance=1e-9,kernel=kernel,link_frame=True)
            checks = blank.verify(path,length,section,density,mass,kernel)
            # Derived variants have an analytic comparator, not an archived mass.
            checks["analytic_mass_kg"] = checks.pop("archived_mass_kg")
            walls = measured_walls(path,kernel)
            if any(abs(x-d["wall"])>1e-6 for x in walls.values()):
                raise ValueError("Imported material walls differ from requested gauge")
            if name=="nominal" and not math.isclose(checks["volume_implied_mass_kg"],src["readback"]["archived_mass_kg"],rel_tol=1e-9):
                raise ValueError("Nominal design mass did not reproduce")
            rows[name] = dict(dimensions_mm=d,step_file=path.name,step_sha256=sha(path),readback=checks,measured_walls_mm=walls)
        receipt = dict(schema="daedalus.base_blank_dimensional_bounds.v1",scope=__doc__,bounds_mm=bounds_mm,variants=rows,
                       source_manifest_sha256=MANIFEST_SHA,source_step_sha256=src["step_sha256"],
                       parent_assembly_sha256=src["design_sha256"],parent_link_sha256=src["link_sha256"],
                       frame=src["frame"],density_kg_m3=src["density_kg_m3"],material_id=src["material_id"])
        (output/"manifest.json").write_text(json.dumps(receipt,sort_keys=True,indent=2,allow_nan=False)+"\n")
        output.rename(directory)
    return receipt


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True,help="New directory for three verified STEP files and manifest")
    for axis in AXES:
        parser.add_argument("--"+axis.replace("_","-")+"-mm",dest=axis,nargs=2,type=float,required=True,metavar=("MIN","MAX"))
    args = vars(parser.parse_args())
    export(args.pop("output"),args)
