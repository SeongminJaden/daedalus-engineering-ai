"""Finite wrench sensitivity at three frozen joint configurations per endpoint."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_probe_loaded_optimizer as optimizer

SOURCE = ("embodiment-arch-probe-loaded-optimizer-v1.json",
          "8dd9fb0856496f2b364b48ea6327cfd5f517738d798306a44b03724bca64ae2b")
SCALES = (.5,.75,1.,1.25,1.5)


def study():
    prior = optimizer.prior
    fixed = prior.frontier.prior.support.grid.fixed
    optimized = fixed.load(*SOURCE)
    control = fixed.load(*optimizer.SOURCE)
    route_file = prior.frontier.prior.support.grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    if (optimized["sources"][optimizer.SOURCE[0]]!=optimizer.SOURCE[1] or
            any(s["sources"][route_file[0]]!=route_file[1] for s in (control,optimized))
            or not all(optimized[k]==control[k] for k in ("task","wrench","policy_contract_sha256"))
            or optimized["policy_contract_sha256"]!=fixed.bc._digest(fixed.clone.contract())):
        raise ValueError("Route, wrench or checkpoint mismatch")
    wrenches = {scale:dict(optimized["wrench"]) for scale in SCALES}
    for scale,wrench in wrenches.items():
        for key in ("force_n","free_couple_nm"):
            wrench[key]=(scale*np.array(wrench[key])).tolist()
    rows,coeffs = [],{}
    for row,ref in zip(optimized["rows"],control["rows"],strict=True):
        metadata = {k:v for k,v in row.items() if k!="designs"}
        if metadata!={k:v for k,v in ref.items() if k!="designs"}:
            raise ValueError("Endpoint lineage differs")
        arm=fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        arm.tool_offset_m+=route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m=row["height_mm"]/1000
        designs=[]
        for c,old in zip(row["designs"],ref["designs"],strict=True):
            variant=prior.beam.registered.prior.wall.section_arm(arm,(50,70,c["wall_mm"]))
            if fixed.bc._digest(variant.model_dump(mode="json"))!=c["design_sha256"] or c["design_sha256"]!=old["design_sha256"]:
                raise ValueError("Gauge identity differs")
            link=variant.link("forearm")
            key=fixed.bc._digest(link.model_dump(mode="json"))
            if key not in coeffs:
                coeffs[key]=prior.beam.coefficients(link)
            states={}
            for method,s in c["states"].items():
                before, after = old["states"][method]["before"],old["states"][method]["after"]
                if s["initial"]["q_rad"]!=before["q_rad"] or s["q_sha256"]!=fixed.bc._digest(before["q_rad"]):
                    raise ValueError("Initial state differs")
                observations={}
                for label,snapshot,baseline in (("original",before,before["loaded_error_m"]),
                        ("unconditional",after,after["loaded_error_m"]),("optimized",s["final"],s["final"]["objective_m"])):
                    q=snapshot["q_rad"]
                    fk=forward_kinematics(variant,q)
                    raw=fk.tool_position()-row["goal_m"]
                    demands=[]
                    for scale,wrench in wrenches.items():
                        load=prior.beam.demand(variant,fk,wrench,coeffs[key])
                        residual=raw+load["tcp_displacement_base_m"]
                        error=float(np.linalg.norm(residual))
                        if scale==1. and (baseline!=error or load!=snapshot["load"]):
                            raise ValueError("Nominal static replay differs")
                        demands.append(dict(scale=scale,displacement_base_m=load["tcp_displacement_base_m"],
                                            residual_m=residual.tolist(),error_m=error))
                    observations[label]=dict(q_sha256=fixed.bc._digest(q),within_limits=bool(variant.within_limits(q,tol=0)),
                                             raw_residual_m=raw.tolist(),demands=demands)
                states[method]=observations
            designs.append(dict(wall_mm=c["wall_mm"],design_sha256=c["design_sha256"],states=states))
        rows.append(dict(**metadata,designs=designs))
    return dict(schema="daedalus.arch_probe_load_scale.v1",sources=dict([SOURCE,optimizer.SOURCE,route_file]),
                task=optimized["task"],policy_contract_sha256=optimized["policy_contract_sha256"],
                wrenches=[dict(scale=k,**v) for k,v in wrenches.items()],rows=rows,
                scope="Fixed joints from the nominal load optimization and controls. Held-out family reused, "
                "base heights repeated. Finite static force/couple scalings, tool-local offset and direction fixed. "
                "No optimization, motion, swept clearance, torque rating or physical measurement.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
