"""Compare one fixed gauge with a sealed budget-conditioned gauge dispatch rule."""
import json

from . import embodiment_triangular_sealed_choice as selection

choice=selection.choice
ARCHIVE=selection.ARCHIVE.with_name("embodiment-triangular-context-policy-v1.json")


def bind(development):
    decisions=selection.select(development)
    contexts=decisions["payload"]["choices"]
    coverage={w:sum(d["scores"][w]["status"]=="passed" for d in contexts.values()) for w in choice.WALLS}
    masses={r["wall_mm"]:r["design"]["combined_mass_kg"] for r in development}
    roster=[w for w in choice.WALLS if coverage[w]>0]
    fixed=min(roster,key=lambda w:(-coverage[w],masses[w],w),default=None)
    spec=dict(source_seal_sha256=decisions["seal_sha256"],fixed_wall=fixed,development_pass_counts=coverage,
              rule="maximize count of passing development budgets; break ties by minimum mass then wall ID",
              context_weight="one vote per registered budget",contexts={
                k:dict(caps=d["caps"],contextual_wall=d["wall"],
                       fixed_development_status=d["scores"][fixed]["status"] if fixed else "unassessed",
                       contextual_development_status=d["scores"][d["wall"]]["status"] if d["wall"] else "no_choice")
                for k,d in contexts.items()})
    return dict(spec=spec,seal_sha256=choice.digest(spec))


def compare(binding,evaluation):
    plan=binding["spec"]
    if choice.digest(plan)!=binding["seal_sha256"]:
        raise ValueError("Invalid mapping seal")
    index=selection.index(evaluation,"evaluation")
    records={}
    totals={}
    for policy in ("fixed","contextual"):
        scores={}
        for name,c in plan["contexts"].items():
            wall=plan["fixed_wall"] if policy=="fixed" else c["contextual_wall"]
            caps=tuple(c["caps"][k] for k in choice.OBJECTIVES)
            score=selection.assessment(index,wall,caps) if wall is not None else None
            scores[name]=dict(wall=wall,status=score["status"] if score else "no_choice",assessment=score)
        records[policy]=scores
        totals[policy]={status:sum(r["status"]==status for r in scores.values())
                        for status in ("passed","failed","unassessed","no_choice")}
    return dict(binding_sha256=binding["seal_sha256"],context_count=len(plan["contexts"]),scores=records,counts=totals,
                unique_evaluation_marks=len({r["id"] for r in evaluation}))


def score_bound(binding, evaluation):
    # A caller can recompute a checksum after changing the mapping.
    if binding != bind(selection.checked_rows("development")):
        raise ValueError("Binding differs from pinned development")
    return compare(binding, evaluation)


def audit():
    plan=bind(selection.checked_rows("development"))
    return dict(schema="daedalus.triangular_context_policy.v1",dataset_sha256=selection.DATA_SHA,
                scenario_scope="retrospective equal-weight budget contexts",binding=plan,
                evaluation=score_bound(plan,selection.checked_rows("evaluation")))


if __name__=="__main__":
    print(selection.dataset.encoded(audit()),end="")
