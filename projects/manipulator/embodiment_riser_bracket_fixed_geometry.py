"""Two forearm walls under one fixed estimator, torque model and predictor at two origins."""
import json

from . import embodiment_riser_bracket_designs as designs
from . import embodiment_riser_bracket_wall as wall
from .embodiment_riser_bracket_phase import verify_fit, history_digest, quantized_history

PARENT = "embodiment-riser-bracket-designs-v1.json"
PARENT_SHA = "da412c90d1a88fdddafb014020eb06cc557bf66afa8511fe2583740c0e23b2bd"
THICK = "embodiment-riser-bracket-wall-v1.json"


def study():
    fixture=wall.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    previous=fixture.load(PARENT,PARENT_SHA)
    thick=fixture.load(THICK,previous["source_sha256"][THICK])
    thin=fixture.load(wall.PARENT,thick["parent_sha256"])
    digests={}
    def select(fit_at,history,source_phase):
        if digests or source_phase!=.5:
            raise ValueError("Expected one early payload fit")
        half,zero=fit_at(.5),fit_at(0.)
        verify_fit(half,thick["early_fit"],zero)
        for phase in (0.,.5):
            digests[str(phase)]=history_digest(quantized_history(history,0.,phase))
        return zero
    live=wall.study(select_fit=select)
    for key in ("sections","limits","baseline","command_sha256","original_support_nm_rad"):
        if live[key]!=thick[key]:
            raise ValueError("Geometry, command or limits changed")
    if live["contrast"]["condition"]!=thick["contrast"]["condition"] or live["baseline"]!=thin["half"]:
        raise ValueError("Unexpected wall or phase registration")
    zero=dict(live["contrast"],condition=dict(live["contrast"]["condition"],velocity_phase=0.))
    contenders=[]
    for i,source in enumerate((thin,dict(half=thick["contrast"],zero=zero))):
        section=live["sections"][i]
        actual=section["dimensions_mm"][2]
        geom=dict(plant=actual,structure=actual,torque=5.94,predictor=5.92,estimator=5.92)
        contenders.append(designs.summarize(("wall_594_estimator_592","wall_596_estimator_592")[i],
                                          geom,section["mass_kg"],source,live["limits"]))
    frontier=designs.rank(contenders)
    if any(contenders[0][k]!=previous["designs"][0][k] for k in
        ("phase_cases","worst_observed","eligible","model_walls_mm","forearm_mass_kg","failure_reasons")):
        raise ValueError("Unchanged thin-wall comparator differs from frozen inputs")
    return dict(schema="daedalus.riser_bracket_fixed_geometry.v1",parent_sha256=PARENT_SHA,
                source_sha256={THICK:previous["source_sha256"][THICK],wall.PARENT:thick["parent_sha256"]},
                command_sha256=live["command_sha256"],limits=live["limits"],thick_zero=zero,thick_zero_fit=live["early_fit"],
                thick_half_fit=thick["early_fit"],quantized_history_sha256=digests,
                structural_samples=live["tracked_samples"],designs=contenders,frontier=frontier,
                scope="Only thick-wall zero-origin behavior was newly simulated. Fixed 5.92 mm estimator and "
                      "predictor, 5.94 mm torque geometry and common bracket-aware control. "
                      "Worst observed values over two origins on one path; no continuous wall or phase guarantee.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
