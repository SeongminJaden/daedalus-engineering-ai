"""Analytic signed torque constraints on one spring rate and integer active-turn choice."""
import math
from . import embodiment_grating_counterbalance as spring

MOTION = ("embodiment-grating-spring-motion-v1.json","55ce75303099baf207698f155d81e5e68ec35bfcd2febe9f60b9ecd600318d51")
HOLDS = ("embodiment-grating-counterbalance-v1.json","077a5443f6b8f4f39729b632a0ef85b2029f2734d57623c983145705a36d2003")
io = spring.drive.io


def bounds(rows,cap):
    if not rows or not math.isfinite(cap) or cap<=0:
        raise ValueError("Invalid demand or cap")
    lo,hi = 0.,math.inf
    lower = upper = None
    for r in rows:
        t,c,other = (r[k] for k in ("shoulder_nm","coefficient_m2","other_nm"))
        if not all(map(math.isfinite,(t,c,other))) or other<0:
            raise ValueError("Invalid signed witness")
        if other>cap or c==0 and abs(t)>cap:
            return None
        if c==0:
            continue
        a,b = sorted(((t-cap)/c,(t+cap)/c))
        if a>lo:
            lo,lower = a,r["id"]
        if b<hi:
            hi,upper = b,r["id"]
    if hi<lo:
        return None
    return dict(min_n_m=lo,max_n_m=hi if math.isfinite(hi) else None,lower_witness=lower,upper_witness=upper)


def audit():
    motion,holds,drive = (io.read(io.choice.ROOT,r) for r in (MOTION,HOLDS,spring.SOURCE))
    if (motion["sources"].get(HOLDS[0])!=HOLDS[1] or holds["sources"].get(spring.SOURCE[0])!=spring.SOURCE[1]
            or motion["candidate"]!=holds["candidate"] or holds["formula_inputs"]!=spring.SPRING
            or spring.SPRING["initial_tension_n"]!=0):
        raise ValueError("Changed model or source lineage")
    rows = []
    def add(key,q,t,other):
        geom = spring.at_angle(q,spring.SPRING)
        rows.append(dict(id=key,q_rad=q,shoulder_nm=t,other_nm=other,
                         coefficient_m2=geom["extension_m"]*geom["signed_moment_arm_m"]))
    structural = True
    for i,case in enumerate(motion["cases"]):
        structural &= all(v for k,v in case["gates"].items() if k!="assisted_torque")
        if [s["tick"] for s in case["samples"]] != list(range(65)):
            raise ValueError("Incomplete motion")
        for s in case["samples"]:
            raw = s["raw_nm"]
            add([i,"motion",s["tick"]],s["q_rad"][1],raw[1],max(abs(t) for j,t in enumerate(raw) if j!=1))
        for stage in ("start","end"):
            h, = (h for h in drive["holds"] if h["donor"]==case["donor"] and h["stage"]==stage)
            structural &= h["structural_and_stock_pass"]
            add([i,stage],h["q_rad"][1],h["shoulder_nm"],h["remaining_peak_nm"])
    cap = drive["registered_caps"]["requested_torque_nm"]
    interval = bounds(rows,cap)
    chosen = None
    if interval and structural:
        # Largest integer coil count satisfying the lower rate bound, while retaining or shortening the active body.
        constant = spring.properties(spring.SPRING)["rate_n_m"]*spring.SPRING["active_turns"]
        n = min(spring.SPRING["active_turns"],math.floor(constant/interval["min_n_m"])) if interval["min_n_m"] else spring.SPRING["active_turns"]
        if n>=1 and (interval["max_n_m"] is None or constant/n<=interval["max_n_m"]):
            spec = dict(spring.SPRING,active_turns=n)
            props = spring.properties(spec)
            audits = []
            for r in rows:
                geom = spring.at_angle(r["q_rad"],spec)
                demand = max(r["other_nm"],abs(r["shoulder_nm"]-geom["assist_nm"]))
                audits.append(dict(id=r["id"],peak_actuator_nm=demand,force_n=geom["tension_n"],energy_j=geom["energy_j"],
                                   estimated_wire_shear_pa=geom["estimated_coil_shear_pa"],margin_nm=cap-demand))
            worst = min(audits,key=lambda r:r["margin_nm"])
            chosen = dict(spec=spec,properties=props,all_torque_samples_pass=all(r["margin_nm"]>=0 for r in audits),
                          worst=worst,audits=audits,additional_mass_allowance_kg=holds["total_added_mass_allowance_kg"]-props["active_wire_mass_estimate_kg"],
                          worst_margin_less_prior_gravity_allowance_nm=worst["margin_nm"]-holds["conditional_added_mass_gravity_bound_nm"])
    return dict(schema="daedalus.grating_spring_rate_choice.v1",sources=dict((MOTION,HOLDS,spring.SOURCE)),inputs=rows,interval=interval,
                shoulder_limit_nm=cap,original_reference_gates_except_torque_pass=structural,selected=chosen,
                scope="Fixed geometry, zero preload, nonnegative ideal rate and bilateral motor torque cap. "
                      "One integer coil count from the analytic interval, unchanged free pin length requires revised ends. "
                      "Peak force and shear are demands, with no rated strength/duty evidence. Added-mass gravity sensitivity "
                      "omits inertia, hardware interference, moving tracking and mounting; no installed qualification.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
