"""Run clean and faulty synthetic controls through the combined bushing screen."""
import json

from scripts import review_workcell_bushing_acceptance as gate
from scripts import study_workcell_bore_section_control as bore
from scripts import study_workcell_material_patch_coverage as patch
from scripts import study_workcell_surface_retessellation as retess


def audit():
    source, _ = gate.surface.material.build()
    name = gate.surface.material.texture.bank.NAMES[0]
    doc, binary = gate.surface.material.parse(source)
    v = gate.surface.material.binding(doc, binary, name)[0].reshape(-1, 3).astype(float)
    center = (v.min(axis=0)+v.max(axis=0))/2
    subdivided = retess.retessellate(source, name)
    controls = dict(identity=source, subdivided=subdivided, contracted=bore.contract(subdivided, name, center),
                    localized_material=patch.fault(subdivided))
    return dict(schema="daedalus.workcell_bushing_acceptance_controls.v1",
                controls={k: gate.review(source, blob) for k, blob in controls.items()},
                scope="Synthetic controls only. A sampled pass does not authorize submission or certify a robot.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
