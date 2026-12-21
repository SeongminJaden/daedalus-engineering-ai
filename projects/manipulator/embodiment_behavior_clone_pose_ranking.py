"""Rank all shared-start triples and perturb the best new nominal choice."""
from itertools import combinations
import json

from . import embodiment_behavior_clone_pose_uncertainty as previous

triples = previous.triples
SOURCE = ("embodiment-behavior-clone-pose-uncertainty-v1.json",
          "0fa80d4640a157318f0dd2d22d0b7abe6821cd911ab33abfe9a81e555d95ff87")


def study():
    load = triples.pair.envelope.fb.dynamics.load
    uncertainty = load(*SOURCE)
    fixed = load(*previous.SOURCE)
    prior = load(*triples.PARENT)
    poses = load(*triples.pair.SOURCES["poses"])["poses"]
    choices = [[0,a,b] for a,b in combinations(sorted(set(map(int,poses))-{0}),2)]
    rows = sorted(triples.screen(prior,poses,choices),key=lambda r:-r["certified_gap_lower_nm"])
    old = {tuple(sorted(r["ticks"])):r for r in fixed["cases"]}
    for r in rows:
        archived = old.get(tuple(r["ticks"]))
        if archived and (r["decision"]!=archived["decision"] or
                         abs(r["margin_nm"]-archived["margin_nm"])>1e-10):
            raise ValueError("Reordered archived control disagrees")
    selected = next(r for r in rows if sorted(uncertainty["ticks"])!=r["ticks"])
    seal = triples.pair.envelope.fb.bc.seal
    ranking = seal(dict(cases=rows,channels=fixed["channels"],mass_limits_kg=fixed["mass_limits_kg"],
        center_half_width_m=fixed["center_half_width_m"], overlap_threshold_nm=fixed["overlap_threshold_nm"]))
    perturbation = previous.perturb(ranking, selected, poses, ranking["content_sha256"])
    return seal(dict(schema="daedalus.bc_pose_ranking.v1",previous_uncertainty_sha256=SOURCE[1],
        fixed_triples_sha256=previous.SOURCE[1],pose_source_sha256=triples.pair.SOURCES["poses"][1],
        ranking=ranking,selected_ticks=selected["ticks"],perturbation=perturbation,
        scope="All nominal triples containing the shared start, sorted by verified minimum separation. "
              "Perturbation tested for the best alternative to the archived winner. Assumes one static load "
              "per model across poses. Directional search only; route timing and settling remain unassessed."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
