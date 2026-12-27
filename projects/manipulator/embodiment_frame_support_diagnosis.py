"""Source-bound ray-intersection diagnosis for previously queried frame-policy requests."""
import json
import math
import numpy as np
from . import embodiment_stratified_episode_export as fmt

CARTON = ("embodiment-frame-carton-rim-v1.json","f79a900151c10b2beea19558790386b78b5611f172b8c548a20348205912264c")
DOWEL = ("embodiment-frame-dowel-screen-v1.json","eea9b73d27c92df6cf46baeb24ba999640d08067e63fc95a027392c1311fecaf")
BUSBAR = ("embodiment-frame-busbar-transfer-v1.json","1dc05e9656cd5390786fd4f19a555946e22801993486109029e3c49319e9e036")
MODEL = ("embodiment-frame-demo-transfer-v1.json","7687399fa1e26c7cbe79fbbf0f3f67589a020cc1c3d3d5101dd2a2b2e4b81430")
TOL = 1e-12


def diagnose(delta, facets, radius):
    d = np.asarray(delta, dtype=float)
    p = np.asarray(facets, dtype=float)
    if (d.shape != (3,) or p.ndim != 2 or p.shape[1] != 4 or not len(p)
            or not np.isfinite(p).all() or not np.isfinite(d).all()
            or not math.isfinite(radius) or radius <= 0 or np.any(p[:,3] >= 0)):
        raise ValueError("Expected finite request and support enclosing the origin")
    length = float(np.linalg.norm(d))
    hull_pass = bool(np.max(p[:,:3] @ d + p[:,3]) <= TOL)
    radial_pass = length <= radius + TOL
    hull_limit = None
    if length > 0:
        rate = p[:,:3] @ (d / length)
        approaching = rate > 0
        if not approaching.any():
            raise ValueError("Unbounded support direction")
        hull_limit = float(np.min(-p[approaching,3] / rate[approaching]))
    reason = ("outside_training_radius" if not radial_pass else
              "direction_outside_hull" if not hull_pass else "inside_both")
    return dict(length_m=length, hull_supported=hull_pass, radial_supported=radial_pass, reason=reason,
                hull_ray_limit_m=hull_limit, radius_m=radius, radial_margin_m=radius-length,
                hull_ray_margin_m=None if hull_limit is None else hull_limit-length)


def audit(root=fmt.ROOT):
    carton,dowel,bus,model = [fmt.read(root,*ref) for ref in (CARTON,DOWEL,BUSBAR,MODEL)]
    body = model["model"]["body"]
    seal = fmt.digest(body)
    if (seal != model["model"]["sha256"] or {carton["registration"]["model"],dowel["model"],bus["registration"]["model"]} != {seal}
            or any(doc["sources"].get(MODEL[0]) != MODEL[1] for doc in (carton["registration"],dowel,bus))
            or fmt.digest(carton["registration"]) != carton["registration_sha256"]):
        raise ValueError("Different frozen policy or registration")
    rows = []
    def record(fixture,mark,name,design,tool,goal,decisions):
        if design != carton["registration"]["designs"][name]:
            raise ValueError("Different design")
        result = diagnose(np.subtract(goal,tool),body["facets"],body["radius_m"])
        static = {}
        for key in ("hull","radial"):
            status = decisions[key]["status"]
            if status not in ("abstained","static_pass","static_fail") or result[key+"_supported"] != (status != "abstained"):
                raise ValueError("Recomputed support differs from archived decision")
            static[key] = None if status=="abstained" else status=="static_pass"
        rows.append(dict(fixture=fixture,mark=mark,arm=name,design=design,tool_m=tool,
                         goal_m=goal,diagnosis=result,archived_static_pass=static))
    for arm in dowel["cases"]:
        for i,mark in enumerate(arm["marks"],1):
            record("dowel",i,arm["length_case"],arm["design"],arm["tool_m"],mark["target_m"],mark["decisions"])
    for name,arm in carton["rows"].items():
        if not arm["admission"]["admitted"]:
            raise ValueError("Request not queried")
        record("carton",1,name,carton["registration"]["designs"][name],arm["tool_m"],
               carton["registration"]["geometry"]["goal_m"],arm["decisions"])
    if any(r["status"] != "geometry_excluded" or r["gate"]["admitted"] for r in bus["decisions"].values()):
        raise ValueError("Busbar exclusion changed")
    return dict(schema="daedalus.frame_support_diagnosis.v1",sources=dict((CARTON,DOWEL,BUSBAR,MODEL)),
                model=seal,rows=rows,busbar=dict(status="geometry_excluded",policy_support=None),
                eligible_on_all_admitted_marks={method:[name for name in ("short","nominal") if all(
                    r["archived_static_pass"][method] is True for r in rows if r["arm"]==name)]
                    for method in ("hull","radial")},
                scope="Reused synthetic requests. Each negative ray margin quantifies the geometric shortening "
                      "at fixed direction needed to reach that boundary, independent of task feasibility. "
                      "No commands changed, no training, no new execution or physical outcome.")


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
