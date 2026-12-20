"""Invert the candidate forearm's hollow-section mass model on a manufacturing grid."""
import argparse
from fractions import Fraction
import json
import math
import struct

from .embodiment_fixture_section_screen import DENSITY, section_arm
from .embodiment_fixture_section_ramp import ref
from .embodiment_fixture_section_support_tolerance import rounded

PILOT_SHA="c24446673457fbf83f7ff844f72397bdf666556c00a7c80004a08e6bd9279a78"


def last_passing(low,high,passes):
    """Largest passing integer in an ordered range, with a known passing lower sentinel."""
    while low < high:
        mid=(low+high+1)//2
        if passes(mid):
            low=mid
        else:
            high=mid-1
    return low


def index(x):
    return struct.unpack(">Q",struct.pack(">d",x))[0]


def value(i):
    return struct.unpack(">d",struct.pack(">Q",i))[0]


def study(mass_cap_kg=.79,grid_mm=.01,wall_tolerance_mm=.02):
    if not all(math.isfinite(v) for v in (mass_cap_kg,grid_mm,wall_tolerance_mm)) or mass_cap_kg<=0 or grid_mm<=0 or wall_tolerance_mm<0:
        raise ValueError("Expected finite positive mass cap and grid step and a finite nonnegative wall tolerance")
    pilot=ref.frozen("embodiment-intermediate-wall-v1.json",PILOT_SHA)
    arm,_,design=ref.inputs("candidate","panel_rows-01")
    def mass(wall):
        return section_arm(arm,(80.,100.,wall)).link("forearm").mass_kg(DENSITY)
    reference=mass(6.)
    if any(r["forearm_mass_kg"]!=reference for r in pilot["cases"]):
        raise ValueError("Mass model no longer matches the frozen 6.00 mm pilot")
    # Positive binary64 values are ordered by their unsigned bit representations.
    geometry_max=math.nextafter(40.,0.)
    stop=last_passing(0,index(geometry_max),lambda i:mass(value(i))<=mass_cap_kg if value(i)/1000>0 else True)
    actual_max=value(stop)
    next_wall=math.nextafter(actual_max,math.inf)
    step=Fraction(str(grid_mm))
    def grid(tolerance):
        tol=Fraction(str(tolerance))
        # Use a lower endpoint representable as a positive wall in the metre-based model.
        smallest_mm=Fraction(math.nextafter(0.,1.))*501
        first=math.ceil((tol+smallest_mm)/step)
        # Both tolerance endpoints must be inside (0,40) mm.
        last=math.ceil((40-tol)/step)-1
        def sample(i):
            center=i*step
            if center-tol<=0 or center+tol>=40:
                return dict(index=i,nominal_mm=float(center) if center<=40 else None,maximum_mass_kg=None,
                            mass_headroom_kg=None,status="invalid_geometry")
            lo=rounded(center-tol,False)
            hi=rounded(center+tol,True)
            valid=lo/1000>0 and hi<=geometry_max and lo<=hi
            weight=mass(hi) if valid else None
            return dict(index=i,nominal_mm=float(center),actual_lower_mm=lo,actual_upper_mm=hi,
                        maximum_mass_kg=weight,mass_headroom_kg=mass_cap_kg-weight if valid else None,
                        status=("passes" if weight<=mass_cap_kg else "over_mass_cap") if valid else "invalid_geometry")
        choice=None
        if last>=first and sample(first)["status"]=="passes":
            best=last_passing(first,last,lambda i:sample(i)["status"]=="passes")
            choice=sample(best)
        return dict(symmetric_wall_tolerance_mm=tolerance,selected=choice,
                    next_thicker_or_first_candidate=sample(choice["index"]+1 if choice else first))
    return dict(schema="daedalus.forearm_wall_mass.v1",pilot_sha256=PILOT_SHA,candidate_design_sha256=design["design_sha256"],
                outer_width_mm=80.,outer_height_mm=100.,length_m=arm.link("forearm").length_m,density_kg_m3=DENSITY,
                reference_6mm_mass_kg=reference,mass_cap_kg=mass_cap_kg,nominal_grid_step_mm=grid_mm,
                maximum_actual_wall_mm=actual_max,maximum_actual_wall_mass_kg=mass(actual_max),
                next_actual_wall_mm=next_wall,next_actual_wall_mass_kg=mass(next_wall) if next_wall<40 else None,
                zero_tolerance_grid=grid(0.),toleranced_grid=grid(wall_tolerance_mm),
                scope="Uniform hollow rectangular forearm only. Positive decimal grid indices start at zero datum. "
                      "Mass increases with wall at fixed outer dimensions, length and density. Replay uses the largest "
                      "thickness for mass and requires a positive wall and open cavity throughout the tolerance band. "
                      "The adjacent floating-point mass boundary describes the model's numerical resolution.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mass-cap-kg",type=float,default=.79)
    p.add_argument("--grid-mm",type=float,default=.01)
    p.add_argument("--wall-tolerance-mm",type=float,default=.02)
    try:
        print(json.dumps(study(**vars(p.parse_args())),indent=2,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        p.error(str(exc))
