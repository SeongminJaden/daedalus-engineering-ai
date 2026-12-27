"""Versioned paired design/clock episodes with lineage-aware prospective censoring."""
import json
import math
from . import embodiment_stratified_episode_export as fmt

SOURCES={
    "chain":("embodiment-micrometer-chain-choice-v1.json","500721be351308782da6a2cdfe2869e1c92b3536ef16a9f755e0ebdbad7f4df9"),
    "72":("embodiment-micrometer-intermediate-clock-v1.json","481f92b449b8c0dec3d5ea6afdcc04fd0d9b65d0491747a586bd1983b3408406"),
    "80":("embodiment-micrometer-reserve-retime-v1.json","654f30d8d8881a3de7c82dfcce40f6930c794507ffaebbcea1a9d34cf58ae258"),
    "locator":("embodiment-locator-fork-transfer-v1.json","453882a33e2dbe03d66f126e08242fbe5bad7821f2ae4027fd59d4f95da0823b")}
WALLS=("3.59","3.61")
CLOCKS=(64,72,80)


def export(root=fmt.ROOT):
    d={key:fmt.read(root,*ref) for key,ref in SOURCES.items()}
    e=d["chain"]["evidence"]
    model=e["models"]["isotropic"]
    loc=d["locator"]
    p=loc["registration"]
    if (fmt.digest(p)!=loc["registration_sha256"] or loc["status"]!="geometry_excluded"
            or all(p["checks"].values()) or any(loc[k] is not None for k in ("action","ik","forecast","run","passed"))):
        raise ValueError("Invalid censored locator evidence")
    group=fmt.digest([model,*[e["designs"][w]["policies"][model]["high"]["trace"] for w in WALLS]])
    rows=[]
    seen=set()
    for w in WALLS:
        design=e["designs"][w]
        chain=design["policies"][model]
        for ticks in CLOCKS:
            cell=chain["strip"] if ticks==64 else None
            key="chain"
            if w=="3.61" and ticks!=64:
                key=str(ticks)
                rec=d[key]
                run=rec["run"]
                if (rec["model"]!=model or rec["start"]["identity"]!=design["identity"]
                        or rec["start"]!=d["80"]["start"] or rec["action"]!=d["80"]["action"]
                        or run["ticks"]!=ticks or fmt.digest(run["trace"])!=run["trace_sha256"]
                        or d["80"]["old"]["predecessor_trace"]!=chain["high"]["trace"]
                        or d["80"]["old"]["trace"]!=chain["strip"]["trace"]
                        or d["72"]["controls"][0]["trace_sha256"]!=chain["strip"]["trace"]):
                    raise ValueError("Unmatched executed continuation")
                cell=dict(trace=run["trace_sha256"],passed=rec["assessment"]["passed"] and all(run["checks"].values()),
                          measured=dict(requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"]))
            for task in ("micrometer","locator"):
                row=dict(id=fmt.digest([group,w,ticks,task]),group=group,wall_mm=w,ticks=ticks,task=task,
                         arm=design["identity"]["arm_sha256"],mass_kg=design["identity"]["mass_kg"],model=model,
                         use="development" if task=="micrometer" else "evaluation_only",status="unobserved",
                         trace=None,source=None,metrics=None,passed=None,predecessor=None)
                if task=="micrometer" and cell:
                    legs=[chain["lattice"],chain["high"],cell]
                    row.update(source=SOURCES[key][0],status="executed",passed=all(l["passed"] is True for l in legs),
                        trace=cell["trace"],predecessor=chain["high"]["trace"],metrics=dict(route_s=4+ticks/32,
                        peak_torque_nm=max(l["measured"]["requested_nm"] for l in legs),
                        peak_stress_pa=max(l["measured"]["stress_pa"] for l in legs)))
                    if row["trace"] in seen:
                        raise ValueError("Duplicate continuation trace")
                    seen.add(row["trace"])
                elif task=="locator" and w=="3.61" and ticks==72:
                    if (p["predecessor"]!=cell["trace"] or p["start"]["identity"]!=design["identity"] or
                            p["model"]!=model or p["ticks"]!=ticks or fmt.digest({k:run["trace"][-1][k] for k in
                            ("q_rad","qd_rad_s","reference_q_rad")})!=p["start"]["release_sha256"]):
                        raise ValueError("Different prospective release")
                    row.update(status="geometry_excluded",source=SOURCES["locator"][0],predecessor=p["predecessor"],
                               registration=loc["registration_sha256"],failed_guards=sorted(k for k,v in p["checks"].items() if not v))
                rows.append(row)
    return dict(schema="daedalus.continuation_episode_panel.v1",sources=dict(SOURCES.values()),rows=rows,
                scope="Reused prefix and development executions, one prospective geometry-only exclusion. All rows share "
                "a lineage group. Metrics cover the full three-mark route; locator metrics would require another motion. "
                "No independent commissioning, policy training, or installed qualification.")


def select(development,objective,stress_pa=91500.,torque_nm=3.58,deadline_s=6.5):
    if objective not in ("route_s","peak_torque_nm") or any(not math.isfinite(v) or v<=0 for v in (stress_pa,torque_nm,deadline_s)):
        raise ValueError("Invalid objective or caps")
    keys=[(r["wall_mm"],r["ticks"]) for r in development]
    if sorted(keys)!=[(w,t) for w in WALLS for t in CLOCKS] or any(
            r["task"]!="micrometer" or r["use"]!="development" for r in development):
        raise ValueError("Expected the complete development panel")
    feasible=[]
    for r in development:
        m=r["metrics"]
        if r["status"]=="executed" and r["passed"] is True and r["trace"] and m and (
                m["peak_torque_nm"]<=torque_nm and m["peak_stress_pa"]<=stress_pa and m["route_s"]<=deadline_s):
            feasible.append(r)
    best=min(feasible,key=lambda r:(r["metrics"][objective],r["mass_kg"],r["ticks"],r["id"]),default=None)
    return dict(objective=objective,stress_pa=stress_pa,torque_nm=torque_nm,deadline_s=deadline_s,
                input_sha256=fmt.digest(development),selected=best["id"] if best else None)


def report():
    panel=export()
    dev=[r for r in panel["rows"] if r["use"]=="development"]
    results=[]
    for objective in ("route_s","peak_torque_nm"):
        receipt=select(dev,objective)
        chosen=next((r for r in dev if r["id"]==receipt["selected"]),None)
        target=next((r for r in panel["rows"] if chosen and r["task"]=="locator" and
                     (r["wall_mm"],r["ticks"])==(chosen["wall_mm"],chosen["ticks"])),None)
        results.append(dict(receipt=receipt,prospective_row=target["id"] if target else None,
                            prospective_status=target["status"] if target else None))
    return dict(panel=panel,decisions=results)


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
