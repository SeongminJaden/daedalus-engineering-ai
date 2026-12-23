"""Screen three deterministic alternate IK seed postures per local policy abstention.

Both 90 mm-base arms retain their original solver, targets, model, gate and
stock definitions. Candidate endpoint qualification requires IK residual/limits
and positive gaps for all nonadjacent hollow stocks. All adjacent pair statuses
are retained. No position-only IK seed is a commanded motion or a physical mount.
"""
import json

from . import embodiment_arch_abstention_timing as prior

SOURCE = "embodiment-arch-abstention-timing-v1.json"
SHA = "54d3dd1ed17000c7b7d71bb97aafab259109feab7e2b076e4c66c9f2b9f7bf11"
MAP = "embodiment-arch-probe-support-map-v1.json"


def seeds(q):
    for name, j, value in (("wrist_pitch_minus",4,q[4]-.7),("wrist_pitch_plus",4,q[4]+.7),
                           ("elbow_reflected",2,-q[2])):
        changed = list(q)
        changed[j] = value
        yield name,changed


def study():
    mapping = prior.mapping
    fixed = mapping.grid.fixed
    parent = fixed.load(SOURCE,SHA)
    src = fixed.load(MAP,parent["sources"][MAP])
    roster = fixed.load(*mapping.SOURCE)
    route_key = mapping.grid.base.stock.SOURCE
    route = fixed.load(*route_key)
    if src["sources"][route_key[0]] != route_key[1] or parent["task"] != src["task"]:
        raise ValueError("Route or task mismatch")
    kernel = mapping.grid.base.stock.cad.require_kernel()
    cases = []
    for arm_row in parent["cases"]:
        sha = arm_row["design_sha256"]
        seed, = [c for c in roster["cases"] if c["design_sha256"] == sha]
        c, = [c for c in src["cases"] if c["design_sha256"] == sha]
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),arm_row["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        q = seed["seed_rad"]
        if (fixed.bc._digest(arm.model_dump(mode="json")) != sha or fixed.bc._digest(q) != arm_row["seed_sha256"]
                or c["height_mm"] != 90 or c["pair_id"] != arm_row["pair_id"]):
            raise ValueError("Different seed or model")
        rows = []
        for row,site in zip(arm_row["rows"],c["sites"],strict=True):
            if row["target_sha256"] != site["target_sha256"] or row["gate"] != site["status"]:
                raise ValueError("Target or gate mismatch")
            ik = site["direct_ik"]
            report = dict(name=row["name"],target_sha256=row["target_sha256"],goal_m=row["goal_m"],
                          gate=row["gate"],source_status=row["status"],source_ik=ik,
                          original_stock=site["direct_stock"],attempts=[],any_alternate_qualifies=None)
            rows.append(report)
            if row["status"] != "kinematic_candidate":
                continue
            if site["response"] is not None or row["gate"] != "abstained":
                raise ValueError("Expected an abstained local target")
            for name,initial in seeds(q):
                a = dict(name=name,seed_rad=initial,seed_sha256=fixed.bc._digest(initial),ik=None,stock=None,
                         status="seed_outside_joint_limits",qualifies=False)
                report["attempts"].append(a)
                if not arm.within_limits(initial,tol=0.):
                    continue
                result = fixed.bc.solve_position(arm,row["goal_m"],initial,ik["position_tolerance_m"],
                                                 ik["output_limits_nm"],ik["iterations_per_seed"],2700.)
                a.update(ik=result,status=result["position_status"])
                if result["position_status"]=="reached" and result["within_joint_limits"]:
                    contact = mapping.stock(arm,result["retarget_q_rad"],kernel)
                    a.update(stock=contact,qualifies=contact["nonadjacent_clear"],
                             status="endpoint_clear" if contact["nonadjacent_clear"] else "endpoint_interference_or_touch")
            report["any_alternate_qualifies"] = any(a["qualifies"] for a in report["attempts"])
        cases.append(dict(**{k:arm_row[k] for k in ("pair_id","forearm_change_m","seed_sha256","design_sha256")},rows=rows))
    return dict(schema="daedalus.arch_abstention_postures.v1",scope=__doc__,sources={SOURCE:SHA,**parent["sources"],route_key[0]:route_key[1]},
                task=parent["task"],checkpoint_file_sha256=parent["checkpoint_file_sha256"],contract_sha256=parent["contract_sha256"],
                seed_protocol="Original seed controls retained; independently add ±0.7 rad to wrist pitch or reflect elbow angle. No clamping.",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
