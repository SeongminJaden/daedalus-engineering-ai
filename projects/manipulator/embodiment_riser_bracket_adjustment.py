"""Worst residual gap and interference for discrete measured bracket adjustment."""
import argparse
from fractions import Fraction
import json

from . import embodiment_riser_bracket_tolerance as tolerance

PARENT="embodiment-riser-bracket-tolerance-v1.json"
PARENT_SHA="55e8c901cc4533a4fd655353138ca83dd5e4d58099c2f0e15ebe25132aa262b5"


def decimal(value):
    return Fraction(str(value))


def screen(gaps,step,shorten,extend,error):
    lo,hi=map(decimal,gaps)
    step,shorten,extend,error=map(decimal,(step,shorten,extend,error))
    if lo>hi or step<=0 or min(shorten,extend,error)<0:
        raise ValueError("Expected ordered gaps, positive step and nonnegative travel/error")
    first,last=-(shorten//step),extend//step
    if last-first>4096:
        raise ValueError("At most 4097 adjustment settings supported")
    extrema={}
    for i in range(first,last+1):
        cmd=i*step
        # Closed midpoint boundaries allow either neighboring setting at an exact tie.
        lower=None if i==first else cmd-step/2
        upper=None if i==last else cmd+step/2
        a=lo if lower is None else max(lo,lower-error)
        b=hi if upper is None else min(hi,upper+error)
        if a>b:
            continue
        for side,true,sign in (("gap",b,1),("interference",a,-1)):
            value=sign*(true-cmd)
            if side in extrema and value<=extrema[side][0]:
                continue
            measured=true
            if lower is not None:
                measured=max(measured,lower)
            if upper is not None:
                measured=min(measured,upper)
            if abs(measured-true)>error or (lower is not None and measured<lower) or (upper is not None and measured>upper):
                raise ValueError("Computed witness failed replay")
            extrema[side]=(value,dict(true_mismatch_mm=float(true),measured_mm=float(measured),
                                      measurement_error_mm=float(measured-true),index=i,command_mm=float(cmd),
                                      signed_residual_mm=float(true-cmd)))
    return dict(step_mm=float(step),requested_shorten_mm=float(shorten),requested_extend_mm=float(extend),
                effective_travel_mm=[float(first*step),float(last*step)],allowed_settings=last-first+1,
                measurement_error_bound_mm=float(error),
                residuals={side:dict(maximum_mm=float(max(0,value)),witness=witness if value>=0 else None)
                           for side,(value,witness) in extrema.items()})


def study(step=.05,shorten=.25,extend=.25,error=.01):
    old=tolerance.bracket.sphere.sampled.feedback.runner.fixture.load(PARENT,PARENT_SHA)
    gap=old["signed_gap_mm"]
    return dict(schema="daedalus.riser_bracket_adjustment.v1",parent_sha256=PARENT_SHA,installed_mismatch_mm=gap,
                fixed=screen(gap,step,0,0,error),adjustable=screen(gap,step,shorten,extend,error),
                limited_travel_control=screen(gap,.05,.20,.15,.01),
                exact_measurement_control=screen(gap,step,shorten,extend,0),
                lateral_footprints_from_parent=old["minimum_projected_footprints"],
                scope="Measure the complete signed mismatch (standoff minus strut length) with bounded net additive error. "
                      "Set and lock the nearest available zero-origin axial increment, saturating at travel limits. "
                      "Either adjacent command is allowed at exact ties. Positive residual is a gap, negative is interference. "
                      "Exact commanded travel assumed; lateral footprints are conditional on axial contact. No preload, "
                      "backlash, seating deformation, adjustment repeatability or hardware fit qualification.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name,default in (("step",.05),("shorten",.25),("extend",.25),("error",.01)):
        parser.add_argument("--"+name+"-mm",type=float,default=default)
    args=parser.parse_args()
    print(json.dumps(study(args.step_mm,args.shorten_mm,args.extend_mm,args.error_mm),indent=2,sort_keys=True,allow_nan=False))
