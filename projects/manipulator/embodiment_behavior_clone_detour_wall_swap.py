"""Cross the two observed lookup estimates across fixed physical endpoint plants."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_behavior_clone_detour_wall_exact as exact

SOURCE = ("embodiment-behavior-clone-detour-wall-exact-v1.json",
          "547a0767a96932bcfb84df99fcea614ad4843f7fa95d6a40ef75c684492aae52")


def study():
    control = exact.control
    matrix = control.matrix
    baseline = matrix.load(*SOURCE)
    thick = matrix.load(*control.SOURCE)["thick"]
    lookup = {"thin": matrix.load(*matrix.THIN), "thick": thick}
    assignments = [("thin", "thick"), ("thick", "thin")]
    estimates = {case: row["controller_mass_from_command_three_kg"] for case, row in lookup.items()}
    cells = {}
    with ProcessPoolExecutor(max_workers=2) as pool:
        arguments = [(plant, estimates[source]) for plant, source in assignments]
        for (plant, source), (run, metrics) in zip(assignments, pool.map(control.endpoint, arguments)):
            own = lookup[plant]["run"]
            known = baseline["exact_runs"][plant]
            for ref in (own, known):
                if (run["commands"][:2] != ref["commands"][:2]
                        or run["commands"][2]["update_state"] != ref["commands"][2]["update_state"]
                        or run["payload_kg"] != ref["payload_kg"] or run["payload_kg"] != .275):
                    raise ValueError("Plant comparison requires identical pre-adoption conditions")
            cells[plant] = dict(crossed_run=run, crossed_estimate_source=source,
                outcomes={plant: baseline["estimate_outcomes"][plant], source: metrics, "exact": baseline["exact_outcomes"][plant]},
                common_hold_ticks=matrix.common_samples({plant:own, source:run, "exact":known}))
    return matrix.seal(dict(schema="daedalus.bc_detour_wall_swap.v1",exact_source_sha256=SOURCE[1],
        thin_source_sha256=matrix.THIN[1],matrix_source_sha256=control.SOURCE[1],physical_payload_kg=.275,
        lookup_estimates_kg=estimates, cases=cells,
        scope="Offline estimator-output intervention. The crossed estimate was measured on the other plant and injected at command three. Nominal controller geometry and actual-gravity scoring retained. No second observation or oracle input to the lookup."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
