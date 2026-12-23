"""Discrete gauge frontier over the worse of two archived endpoint methods."""
import argparse
import json
import math
from core.assembly import forward_kinematics
from core.materials import get_material
from . import embodiment_arch_probe_support_wrench as prior

SOURCE = ("embodiment-arch-probe-support-wrench-v1.json",
          "0a29d3fbf8aa182059334f9d41ed07275ed71a917d3ac07b3a3605665274e1c5")
GAUGES_MM = (1.5,2,2.5,3,4)
METRICS = ("peak_von_mises_pa","tcp_displacement_m")


def admissible(worst,stress_pa,tcp_m):
    limits = (stress_pa,tcp_m)
    if any(x is not None and (not math.isfinite(x) or x < 0) for x in limits):
        raise ValueError("Caps must be finite and nonnegative")
    if any(x is not None and worst[k] > x for k,x in zip(METRICS,limits)):
        return False
    return None if None in limits else True


def study(stress_pa=None,tcp_m=None):
    fixed = prior.support.grid.fixed
    source = fixed.load(*SOURCE)
    mapped = fixed.load(*prior.SOURCE)
    route_source = prior.support.grid.base.stock.SOURCE
    route = fixed.load(*route_source)
    if source["sources"][prior.SOURCE[0]] != prior.SOURCE[1] or source["sources"][route_source[0]] != route_source[1]:
        raise ValueError("Source lineage differs")
    coeffs = {}
    rows = []
    for original in source["rows"]:
        match, = (c for c in mapped["cases"] if c["design_sha256"]==original["design_sha256"])
        site, = (s for s in match["sites"] if s["target_sha256"]==original["target_sha256"])
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),match["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = match["height_mm"]/1000
        if (fixed.bc._digest(arm.model_dump(mode="json")) != match["design_sha256"]
                or match["seed_sha256"] != original["seed_sha256"]):
            raise ValueError("Design or seed differs")
        candidates = []
        for wall in GAUGES_MM:
            variant = prior.beam.registered.prior.wall.section_arm(arm,(50,70,wall))
            link = variant.link("forearm")
            design_id = fixed.bc._digest(variant.model_dump(mode="json"))
            link_id = fixed.bc._digest(link.model_dump(mode="json"))
            if link_id not in coeffs:
                coeffs[link_id] = prior.beam.coefficients(link)
            states = {}
            for name,q in (("clone",site["increment"]["q_after_rad"]),("direct_ik",site["direct_ik"]["retarget_q_rad"])):
                ref = original["states"][name]
                pose = forward_kinematics(variant,q)
                if fixed.bc._digest(q) != ref["q_sha256"] or pose.tool_position().tolist() != ref["achieved_xyz_m"]:
                    raise ValueError("Endpoint identity differs")
                load = prior.beam.demand(variant,pose,source["wrench"],coeffs[link_id])
                zero = prior.beam.demand(variant,pose,source["zero_wrench"],coeffs[link_id])
                if wall in (2,4):
                    archived = ref["walls"][str(wall)]
                    if (design_id,load,zero) != (archived["design_sha256"],archived["load"],archived["zero_load"]):
                        raise ValueError("Archived control differs")
                states[name] = dict(q_sha256=ref["q_sha256"],load=load,zero=zero)
            worst = {k:max(s["load"][k] for s in states.values()) for k in METRICS}
            candidates.append(dict(wall_mm=wall,design_sha256=design_id,states=states,worst=worst,
                forearm_mass_kg=link.mass_kg(get_material(link.genome.material_id).density_kg_m3),
                eligible=admissible(worst,stress_pa,tcp_m)))
        first = next((c["wall_mm"] for c in candidates if c["eligible"]),None)
        rows.append(dict(**{k:v for k,v in original.items() if k!="states"},candidates=candidates,
                         least_tested_eligible_wall_mm=first))
    common = [wall for i,wall in enumerate(GAUGES_MM) if all(r["candidates"][i]["eligible"] is True for r in rows)]
    return dict(schema="daedalus.arch_probe_gauge_frontier.v1",sources=dict([SOURCE,prior.SOURCE,route_source]),
                task=source["task"],policy_contract_sha256=fixed.bc._digest(source["policy"]),wrench=source["wrench"],
                zero_wrench=source["zero_wrench"],illustrative_caps=dict(stress_pa=stress_pa,tcp_m=tcp_m),
                common_eligible_tested_gauges_mm=common,rows=rows,scope=source["scope"]+
                " Caps are caller-supplied scenario inputs. Frontier is discrete over two observed methods.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stress-pa",type=float)
    parser.add_argument("--tcp-m",type=float)
    args = parser.parse_args()
    print(json.dumps(study(args.stress_pa,args.tcp_m),indent=2,allow_nan=False))
