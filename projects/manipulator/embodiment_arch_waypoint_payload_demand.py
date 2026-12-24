"""Rigid point payload at the archived extended TCP, with zero rotational inertia.

The prescribed path, clocks and stock solids are unchanged. Torque adds the
point's gravity, translational inertia and velocity bias. To use the existing
linear beam kernel at its reference density, divide physical payload mass by
the body-density ratio inside the kernel and multiply its response by the ratio.
This preserves physical payload forces while scaling body self-loads. Distinct
peak metrics can occur at different samples. No gripper/payload geometry,
closed-loop response, vibration, motor ratings or material limits are supplied.
"""
import json
import numpy as np
from . import embodiment_arch_waypoint_wall_demand as wall

SOURCE = ("embodiment-arch-waypoint-wall-demand-v1.json",
          "6d0f95307ee3abcd8971c7aed894ecb6d7125b83fbacc3d1b3de367745150f39")
MASSES = (0., .125, .250)


def study():
    grid = wall.prior.work.clearance.local.grid
    fixed = grid.fixed
    parent = fixed.load(*SOURCE)
    route = fixed.load(*wall.prior.work.SOURCE)
    if (parent["target_sha256"],parent["seed_sha256"],parent["via_sha256"]) != (
            route["target_sha256"],route["seed_sha256"],route["via_sha256"]):
        raise ValueError("Source route identity changed")
    stock = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), route["forearm_change_m"])
    stock.tool_offset_m += fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    stock.link("base_column").genome.section.outer_height_m = route["height_mm"]/1000
    beam = wall.prior.beam
    ratio = parent["density_kg_m3"]/beam.payload.base.DENSITY
    results = []
    for design in parent["designs"]:
        arm = wall.section_arm(stock,(50,70,design["wall_mm"]))
        if fixed.bc._digest(arm.model_dump(mode="json")) != design["design_sha256"]:
            raise ValueError("Payload is paired to a different rigid assembly")
        elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm")
        for name, case in design["cases"].items():
            traces = {m:[] for m in MASSES}
            for row in case["samples"]:
                q,v,a = (np.array(row[k]) for k in ("q_rad","qd_rad_s","qdd_rad_s2"))
                matrix,gravity,bias = beam.payload.point_terms(arm,q,v,1.,beam.payload.TCP)
                unit_torque = matrix@a + gravity + bias
                fields = ("leg","index","time_s","torque_nm",*wall.prior.METRICS,"elbow_projection_error_nm")
                traces[0.].append({k:row[k] for k in fields})
                for m in MASSES[1:]:
                    tau = row["torque_nm"] + m*unit_torque
                    result = beam.response(arm,design["section"],(q,v,a),m/ratio,tau/ratio,elbow)
                    traces[m].append(dict(leg=row["leg"],index=row["index"],time_s=row["time_s"],
                                          torque_nm=tau.tolist(),max_abs_torque_nm=float(np.max(abs(tau))),
                                          **{k:ratio*result[k] for k in
                                             ("peak_stress_pa","tip_displacement_m","elbow_projection_error_nm")}))
            for m, samples in traces.items():
                peaks = {k:max(r[k] for r in samples) for k in wall.prior.METRICS}
                results.append(dict(wall_mm=design["wall_mm"],design_sha256=design["design_sha256"],
                                    route=name,payload_kg=m,forearm_mass_kg=design["section"]["mass_kg"],
                                    source_trace_sha256=fixed.bc._digest(case["samples"]), samples=samples,peaks=peaks))
    return dict(schema="daedalus.arch_waypoint_payload_demand.v1", scope=__doc__,
                sources={**parent["sources"],SOURCE[0]:SOURCE[1]}, results=results,
                tcp_local_center_m=beam.payload.TCP, density_ratio=ratio,
                **{k:parent[k] for k in ("task","gate","seed_sha256","via_sha256","target_sha256",
                                         "checkpoint_file_sha256","total_duration_s","leg_duration_s",
                                         "stock_controls","density_kg_m3","joint_names")})


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, separators=(",",":"), allow_nan=False))
