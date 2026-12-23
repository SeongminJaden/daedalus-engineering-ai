"""Paired wall-gauge tradeoff under the pinned 1 Nm route couple at frozen IK knots."""
import json
import numpy as np
from . import embodiment_route_couple_drift as drift
from .embodiment_arch_wrench_stress import stresses
from .embodiment_fixture_section_screen import section_arm

SOURCE = ("embodiment-route-couple-drift-v1.json","e6d844bcb4745dc157619ab130dc9ad71fa72df277c72e9087816315deffffd2")
GAUGES_MM = (4,3,2)


def study():
    prior=drift.design.prior
    src=prior.load(*SOURCE)
    cases=[]
    for original in src["cases"]:
        arm=prior.clone.bc._changed_forearm_length(prior.clone.bc.build_arm(),original["forearm_change_m"])
        if prior.clone.bc._digest(arm.model_dump(mode="json"))!=original["design_sha256"]:
            raise ValueError("Source design mismatch")
        for wall in GAUGES_MM:
            variant=section_arm(arm,(50,70,wall))
            link=variant.link("forearm")
            digest=prior.clone.bc._digest(variant.model_dump(mode="json"))
            if wall==4 and digest!=original["design_sha256"]:
                raise ValueError("Reference section mismatch")
            points=[]
            for row in original["rows"]:
                for mode in ("position_only","fixed_orientation"):
                    src_pose=row[mode]
                    entry=dict(target_id=row["target_id"],pose_target_id=row["pose_target_id"],mode=mode,
                               status=src_pose["source_status"],demand=None)
                    points.append(entry)
                    if src_pose["angular_response"] is None:
                        continue
                    old=src_pose["angular_response"]
                    local=np.asarray(old["moment_local_nm"])
                    # Reuse the original local moment; section gauge changes no rigid axes or knot.
                    angle=drift.response(link,np.eye(3),local)
                    if wall==4 and not np.allclose(angle["rotation_vector_local_rad"],old["rotation_vector_local_rad"],
                                                  rtol=1e-13,atol=1e-16):
                        raise ValueError("Mismatch to frozen angle control")
                    stress=stresses(link,np.zeros(3),local)
                    entry.update(q_sha256=src_pose["q_sha256"],demand=dict(moment_local_nm=local.tolist(),
                                 angular_deflection_rad=angle["total_angle_rad"],
                                 corner_normal_pa=stress["corner_normal_pa"],torsion_shear_pa=stress["signed_torsion_shear_pa"],
                                 peak_von_mises_pa=stress["peak_von_mises_pa"]))
            demands=[p["demand"] for p in points if p["demand"] is not None]
            case=dict(forearm_change_m=original["forearm_change_m"],wall_mm=wall,design_sha256=digest,
                      parent_design_sha256=original["design_sha256"],forearm_mass_kg=link.mass_kg(drift.design.DENSITY),
                      samples=points,excluded_target=original["excluded"],complete=len(demands)==6)
            if case["complete"]:
                case.update(worst_angle_rad=max(d["angular_deflection_rad"] for d in demands),
                            worst_stress_pa=max(d["peak_von_mises_pa"] for d in demands))
            cases.append(case)
    axes=("forearm_mass_kg","worst_angle_rad","worst_stress_pa")
    complete=[c for c in cases if c["complete"]]
    def dominates(a,b):
        return all(a[k]<=b[k] for k in axes) and any(a[k]<b[k] for k in axes)
    return dict(schema="daedalus.route_couple_wall.v1",source_sha256=SOURCE[1],route_sources=src["sources"],
                moment_base_nm=src["couple_base_nm"],stock_density_kg_m3=drift.design.DENSITY,
                minimized_objectives=axes,cases=cases,nondominated_designs=[
                    b["design_sha256"] for b in complete if not any(dominates(a,b) for a in complete)],
                scope="Six matched rigid poses per section. Static incremental angular deflection and outer-corner "
                      "von Mises screen with thin-wall torsional shear. No self-weight, path retarget, controller "
                      "tracking, material allowable or joint flexibility included.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
