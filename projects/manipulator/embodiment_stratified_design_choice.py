"""Policy-conditioned selection with observed, abstained and forecast-withheld strata."""
from . import embodiment_two_datum_design_search as prior

io,digest=prior.io,prior.digest
STRATA=("embodiment-stratified-lattice-transfer-v1.json","13113ba0873498c59b714fd556df8b655b05dbccd80cc8a13ccafa3d193a017c")
CORE=("ejector","lattice","height_95")
CONTEXTS={
    "high_only":(("height_95",),prior.CAPS),
    "three_required":(CORE,prior.CAPS),
    "stress_reserve":(CORE,dict(prior.CAPS,stress_pa=91000.)),
    "torque_and_stress":(CORE,dict(prior.CAPS,stress_pa=91000.,requested_nm=3.562)),
    "all_four":((*CORE,"height_45"),prior.CAPS)}


def outcome(decision,row,model,protocol,seal,state):
    action=decision["action"] or {}
    command=action.get("command_m")
    key=decision["execution"]
    passed=decision["physical_passed"]
    cell=dict(status=decision["status"],branch=action.get("branch"),model_sha256=model,trace=None,measured=None,passed=None)
    if command is None:
        if key is not None or passed is not None or cell["status"] not in ("excluded","abstained"):
            raise ValueError("Unsupported claim for unissued command")
        return cell
    if key!=digest(dict(start=row["start"],protocol_sha256=seal,command_m=command)) or key not in row["executions"]:
        raise ValueError("Missing command witness")
    witness=row["executions"][key]
    a=witness["assessment"]
    if (witness["action"]["command_m"]!=command or witness["start"]!=row["start"] or decision["status"]!=witness["status"]
            or a["goal_m"]!=protocol["selected_goal_m"] or a["passed"]!=passed):
        raise ValueError("Mismatched command or status")
    run=witness["run"]
    if run is None:
        if passed is not None or a["trace_sha256"] is not None or a["metrics"] is not None:
            raise ValueError("Unexecuted task has physical evidence")
        if cell["status"]=="forecast_withheld":
            if witness["forecast"]["allow"] is not False:
                raise ValueError("Missing rejection witness")
            cell["forecast_margins"]=witness["forecast"]["margins"]
        return cell
    if (digest(run["trace"])!=a["trace_sha256"] or run["trace_sha256"]!=a["trace_sha256"] or
            run["ticks"]!=64 or any(run["trace"][0][k]!=v for k,v in state.items()) or type(passed) is not bool):
        raise ValueError("Invalid physical trace or verdict")
    cell.update(status="physical_pass" if passed else "physical_failure",passed=passed,trace=run["trace_sha256"],
                measured=dict(mass_kg=row["start"]["identity"]["mass_kg"],requested_nm=run["peak_requested_nm"],
                              stress_pa=run["stress_pa"],tracking_m=run["trace"][-1]["error_m"],deadline_s=run["ticks"]/32))
    return cell


def augment(data,doc,release_docs):
    registration=doc["registration"]
    p=registration["body"]
    if (digest(p)!=registration["sha256"] or (p["ticks"],p["rates_hz"],p["payload_kg"])!=(64,[32,256],.15)
            or data["models"]!=dict(frozen=p["model_sha256"],combined=p["combined_model_sha256"])):
        raise ValueError("Wrong policy or paired protocol")
    owned={cell["trace"]:(task,w) for w,d in data["designs"].items() for cells in d["policies"].values()
           for task,cell in cells.items() if cell["trace"]}
    new=set()
    for h in ("45","95"):
        case=doc["cases"].get(h)
        if not case or case["status"]=="no_eligible_site":
            continue
        reg=case["registration"]
        branch=reg["body"]
        if (digest(branch)!=reg["sha256"] or branch["paired_registration_sha256"]!=registration["sha256"] or
                any(branch[k]!=p[k] for k in ("starts","ticks","rates_hz","payload_kg","caps","limits","model_sha256","combined_model_sha256")) or
                branch["selected_goal_m"]!=[x/1000 for x in p["screens"][h]["recommended_xyz_mm"]]):
            raise ValueError("Different selected stratum")
        for wall,design in data["designs"].items():
            start=dict(identity=design["identity"],release_sha256=design["release_sha256"])
            matches=[r for r in case["rows"] if r["start"]==start]
            if not matches:
                continue
            if len(matches)!=1 or start not in p["starts"]:
                raise ValueError("Ambiguous release")
            row,=matches
            for label,model in data["models"].items():
                if label not in row["policies"]:
                    continue
                cell=outcome(row["policies"][label],row,model,branch,reg["sha256"],release_docs[wall]["release"])
                task="height_"+h
                if cell["trace"]:
                    if owned.setdefault(cell["trace"],(task,wall))!=(task,wall):
                        raise ValueError("Shared physical trace across tasks or arms")
                    new.add(cell["trace"])
                design["policies"][model][task]=cell
    if len(new)!=doc["unique_plant_runs"]:
        raise ValueError("Distinct physical trace count mismatch")
    data["unique_plant_runs"]=len(owned)
    return data


def audit(root=io.choice.ROOT):
    data=augment(prior.inventory(root),io.read(root,STRATA),{w:io.read(root,ref) for w,ref in prior.RELEASES.items()})
    decisions={name:{label:prior.choose(data,model,caps,tasks) for label,model in data["models"].items()}
               for name,(tasks,caps) in CONTEXTS.items()}
    return dict(schema="daedalus.stratified_design_choice.v1",sources=dict((*prior.SOURCES.values(),*prior.RELEASES.values(),STRATA)),
                evidence=data,decisions=decisions,scope="Retrospective minimum-mass choice from individually executed "
                "mandatory motions at 150 g. Each arm shares its commissioning release across fixtures. "
                "Forecast withholding and policy abstention leave physical outcomes unmeasured; no batch or hardware qualification.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
