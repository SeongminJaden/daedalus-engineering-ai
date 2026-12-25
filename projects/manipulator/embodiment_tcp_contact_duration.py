"""Choose a common duration for two prescribed contact motions under archived scalar limits."""
import json
import numpy as np

from . import embodiment_tcp_contact_motion as motion

SHA = "4fcce716e90dfe20e11ed1361d22810baeb0fa1ec2d082ba7dfd2884eaced065"
ARCHIVE = motion.ARCHIVE.with_name("embodiment-tcp-contact-duration-v1.json")
DURATIONS_MS = (25,50,100)


def select(cases):
    if set(cases)!={"3.5","4.0"}:
        raise ValueError("Missing wall design")
    for rows in cases.values():
        if [r["duration_ms"] for r in rows]!=list(DURATIONS_MS):
            raise ValueError("Missing or duplicate duration")
    feasible = [t for i,t in enumerate(DURATIONS_MS) if all(
        all(v is True for v in cases[w][i]["checks"].values())
        and set(cases[w][i]["checks"])=={"shoulder","force","travel"} for w in cases)]
    return dict(common_passing_ms=feasible,shortest_tested_ms=min(feasible,default=None))


def audit():
    source = motion.holding.passive.wall.source
    pin = source.radial.previous.pinned
    old = pin(motion.ARCHIVE,SHA)
    spring = pin(motion.holding.passive.ARCHIVE,old["spring_source_sha256"])
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases = {}
    for wall,parent in old["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        if source.transfer.wall.properties(arm)["design_sha256"]!=parent["design_sha256"]:
            raise ValueError("Incorrect arm")
        shoulder = parent["shoulder_index"]
        cases[wall] = []
        for duration in DURATIONS_MS:
            scale = old["duration_s"]/(duration/1000)
            rows = []
            for i,r in enumerate(parent["samples"]):
                q,v,a = (np.array(r[k]) for k in ("q_rad","qd_rad_s","qdd_rad_s2"))
                v = v*scale
                a = a*scale**2
                body = motion.inverse_dynamics(arm,q,v,a,spring["density_kg_m3"])
                m,g,b = motion.point_terms(arm,q,v,old["payload_kg"],(0.,0.,0.))
                rotor = np.zeros(arm.dof)
                rotor[shoulder] = old["rotor_inertia_kg_m2"]*a[shoulder]
                total = body+(m@a+g+b)+np.array(r["holding_against_contact_nm"])+rotor
                if duration==100 and total.tolist()!=r["total_required_nm"]:
                    raise ValueError("100 ms signed torque parity failed")
                rows.append(dict(index=i,time_s=r["time_s"]/scale,qd_rad_s=v.tolist(),qdd_rad_s2=a.tolist(),
                                 total_required_nm=total.tolist(),contact_force_n=old["stiffness_n_m"]*r["penetration_m"],
                                 travel_pass=r["joint_limits_pass"]))
            peak = max(rows,key=lambda r:abs(r["total_required_nm"][shoulder]))
            nm = abs(peak["total_required_nm"][shoulder])
            force = max(rows,key=lambda r:r["contact_force_n"])
            cases[wall].append(dict(duration_ms=duration,design_sha256=parent["design_sha256"],samples=rows,
                                    peak_shoulder_nm=nm,peak_index=peak["index"],peak_time_s=peak["time_s"],
                                    peak_force_n=force["contact_force_n"],peak_force_time_s=force["time_s"],
                                    checks=dict(shoulder=nm<=old["shoulder_rated_nm"],force=force["contact_force_n"]<=old["force_limit_n"],
                                                travel=all(r["travel_pass"] for r in rows))))
    return dict(schema="daedalus.tcp_contact_duration.v1",parent_sha256=SHA,posture_sha256=old["posture_sha256"],
                spring_source_sha256=old["spring_source_sha256"],shoulder_rated_nm=old["shoulder_rated_nm"],
                force_limit_n=old["force_limit_n"],cases=cases,decision=select(cases),other_joint_ratings=None,
                tracking=None,thermal_duty=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
