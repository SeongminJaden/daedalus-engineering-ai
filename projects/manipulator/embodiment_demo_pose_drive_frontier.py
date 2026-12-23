"""Five-objective design comparison for six inspection arms at each fixed point load.

All objectives are minimized without weights. Torque and speed extrema are computed
independently on the same 65-point interval grids and can occur at different times.
These sampled design tradeoffs on one synthetic development task establish neither
continuous optima nor installed actuator or material qualification.
"""
import json
from . import embodiment_demo_pose_frontier as frontier

wall=frontier.wall
TRACE="embodiment-demo-pose-drive-full-trace-v1.json"
SHA="960127330f1f11179110fd1028c56e556c6d13250a2e2babae8b36753595280e"
OBJECTIVES=("forearm_mass_kg","peak_abs_shoulder_torque_nm","peak_abs_shoulder_speed_rad_s",
            "peak_root_stress_pa","peak_tip_deflection_m")


def join(trace,structure):
    payload=trace["payload_kg"]
    old=frontier.summarize(structure,payload)
    samples=trace["samples"]
    if (old["design_sha256"]!=trace["design_sha256"] or old["trace_sha256"]!=trace["parent_trace_sha256"]
            or old["source_joint_records_sha256"]!=trace["source_joint_records_sha256"]
            or any(trace[key]!=structure[key] for key in ("wall_mm","change_m"))
            or wall.demo._digest(samples)!=trace["samples_sha256"]):
        raise ValueError("Design, schedule, load or trace identity mismatch")
    if old["exclusions"] or len(samples)!=3*wall.N:
        raise ValueError("Incomplete objective evidence")
    t=max(samples,key=lambda s:abs(s["torque_nm"]))
    v=max(samples,key=lambda s:abs(s["speed_rad_s"]))
    mass,registered_torque,stress,deflection=old["objective_values"]
    if abs(t["torque_nm"])!=registered_torque:
        raise ValueError("Torque maximum differs from structural control")
    def witness(s):
        return {k:s[k] for k in ("interval","grid_index","time_s","torque_nm","speed_rad_s")}
    return dict(change_m=structure["change_m"],wall_mm=structure["wall_mm"],length_m=structure["section"]["length_m"],
                stock_sha256=structure["stock_sha256"],design_sha256=old["design_sha256"],
                source_joint_records_sha256=old["source_joint_records_sha256"],
                structural_load_trace_sha256=old["trace_sha256"],shoulder_samples_sha256=trace["samples_sha256"],
                objective_values=[mass,abs(t["torque_nm"]),abs(v["speed_rad_s"]),stress,deflection],
                torque_peak=witness(t),speed_peak=witness(v))


def study():
    full=wall.payload.load(TRACE,SHA)
    sources={TRACE:SHA,**full["sources"]}
    archives=[wall.payload.load(k,sources[k]) for k in (frontier.mid.SOURCE,frontier.tol.PARENT)]
    identities=("demo_id","split","knots_sha256","grid_points_per_interval")
    if any(a[k]!=full[k] for a in archives for k in identities):
        raise ValueError("Incompatible study identifiers")
    designs={r["design_sha256"]:r for r in archives[0]["cases"]+archives[1]["new_designs"]}
    groups=[]
    for mass in wall.MASSES:
        rows=[join(t,designs[t["design_sha256"]]) for t in full["cases"] if t["payload_kg"]==mass]
        if len(rows)!=6 or {(r["change_m"],r["wall_mm"]) for r in rows}!={(c,w) for c in (-.02,0.) for w in (3,3.5,4)}:
            raise ValueError("Incomplete or duplicated design roster")
        groups.append(dict(payload_kg=mass,candidates=rows,nondominated_designs=frontier.rank(rows)))
    return dict(schema="daedalus.demo_pose_drive_frontier.v1",scope=__doc__,sources=sources,
                **{k:full[k] for k in identities},minimize=OBJECTIVES,groups=groups)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
