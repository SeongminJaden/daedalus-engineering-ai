"""Matched-motion comparison of two registered forearm sections under observed contact."""
import json
import numpy as np
from core.assembly.kinematics import position_jacobian
from . import embodiment_lateral_rotor_replay as rotor
from . import embodiment_bayonet_contact_structure as parent
from . import embodiment_rail_wall_codesign as registry

SHA = "5101bb81b905be265fa567fd4945e500f3f9e1aa3ad4737c47cf07183ce44a10"
REGISTRY_SHA = "c764cd968249d1f6a34e922fa77b61ebc62f50d24346cef5b023057b6b0ff58d"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-bayonet-wall-demand-v1.json")
source = parent.timestep.source


def audit():
    pin = source.radial.previous.pinned
    baseline = pin(parent.ARCHIVE,SHA)
    history = pin(parent.timestep.ARCHIVE,parent.SHA)
    stock = pin(registry.ARCHIVE,REGISTRY_SHA)
    trace = history["refined"]["trace"]
    if (source.digest(trace)!=baseline["trace_sha256"] or history["task_sha256"]!=baseline["task_sha256"]
            or history["identity"]!=baseline["identity"] or stock["part"]!=baseline["identity"]["drive"]
            or stock["rotor_inertia_kg_m2"]!=baseline["identity"]["inertia_kg_m2"] or stock["payload_kg"]!=baseline["payload_kg"]):
        raise ValueError("Different contact trace, drive, inertia or payload")
    release = parent.timestep.parent.touch
    normal = np.asarray(pin(release.ARCHIVE,parent.timestep.parent.drift.SHA)["case"]["normal_world"])
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases = {}
    limits=baseline["limits"]
    for wall in (3.5,4.):
        arm=source.transfer.wall.section_arm(donor,(40,80,wall))
        props=source.transfer.wall.properties(arm)
        if props!=stock["properties"][str(wall)]:
            raise ValueError("Different stock identity")
        beam=tuple(props["beam"][k] for k in ("length_m","ei_y_nm2","ei_z_nm2"))
        names=[j.name for j in arm.actuated_joints()]
        shoulder,elbow=names.index("j2_shoulder"),names.index("j3_elbow")
        measure=release.transition.commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        cad=[measure(trace[r["hold_tick"]]) for r in baseline["cad"]]
        rows=[]
        for r in baseline["rows"]:
            t=r["tick"]; s=trace[t]
            q,v,a=map(np.asarray,(s["q_rad"],s["qd_rad_s"],r["qdd_rad_s2"]))
            force=-normal*s["force_n"]
            load,projected=parent.contact_load(arm,q,v,a,baseline["payload_kg"],force)
            tau=rotor.loaded.payload.torque(arm,q,v,a,baseline["payload_kg"])-position_jacobian(arm,q).T@force
            tau[shoulder]+=stock["rotor_inertia_kg_m2"]*a[shoulder]
            if abs(projected-tau[elbow])>1e-8:
                raise ValueError("Elbow moment projection mismatch")
            stress=max(map(abs,parent.corners(arm.link("forearm"),load["total_root_force_n"],load["total_root_moment_nm"]).values()))
            _,disp=parent.tip_response(*beam,load)
            deflection=float(np.linalg.norm(disp))
            if wall==3.5:
                actual=trace[r["command_tick"]]["command"]["applied_nm"]
                if not np.allclose(tau,actual,atol=1e-8,rtol=0) or stress!=r["stress_pa"] or deflection!=r["tip_displacement_m"]:
                    raise ValueError("Baseline inverse dynamics or beam mismatch")
                torque=actual
            else:
                torque=tau.tolist()
            rows.append(dict(tick=t,side=r["side"],torque_nm=torque,stress_pa=stress,tip_displacement_m=deflection))
        if wall==3.5 and cad!=baseline["cad"]:
            raise ValueError("Stock baseline mismatch")
        peaks=dict(torque_nm=max(max(map(abs,r["torque_nm"])) for r in rows),stress_pa=max(r["stress_pa"] for r in rows),
                   tip_displacement_m=max(r["tip_displacement_m"] for r in rows))
        checks=dict(torque=peaks["torque_nm"]<=limits["torque_cap_nm"],stress=peaks["stress_pa"]<=limits["stress_limit_pa"],
                    displacement=peaks["tip_displacement_m"]<=limits["displacement_limit_m"],
                    sampled_stock=all(len(r["pairs"])==10 and all(p["status"]=="positive_gap" for p in r["pairs"]) for r in cad))
        cases[str(wall)]=dict(design_sha256=props["design_sha256"],forearm_mass_kg=props["beam"]["mass_kg"],
                              peaks=peaks,checks=checks,eligible=all(checks.values()),cad=cad,rows=rows)
    return dict(schema="daedalus.bayonet_wall_demand.v1",sources=[SHA,parent.SHA,REGISTRY_SHA,parent.timestep.parent.drift.SHA],
                task_sha256=baseline["task_sha256"],trace_sha256=baseline["trace_sha256"],baseline_identity=baseline["identity"],
                blocked_drives=baseline["blocked_drives"],limits=limits,cases=cases,
                eligible_wall_mm=[float(w) for w,c in cases.items() if c["eligible"]],changed_plant_task_outcome=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
