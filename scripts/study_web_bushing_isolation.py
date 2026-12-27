"""Exercise compact isolation on a synthetic dual-fault workcell."""
import json

import numpy as np

from scripts import isolate_web_bushing_finding as isolation
from scripts import study_workcell_bore_section_control as bore
from scripts import study_workcell_material_patch_coverage as patch
from scripts import study_workcell_surface_retessellation as retess


def audit():
    material = isolation.material
    source, _ = material.build()
    name = material.texture.bank.NAMES[0]
    doc, binary = material.parse(source)
    points = material.binding(doc, binary, name)[0].reshape(-1, 3).astype(float)
    center = (points.min(axis=0) + points.max(axis=0)) / 2
    candidate = patch.fault(bore.contract(retess.retessellate(source, name), name, center))
    receipt = dict(schema="daedalus.workcell_bushing_receipt.v1", track="WEB", status="completed",
                   source_sha256=material.digest(source), output_sha256=material.digest(candidate),
                   settings_sha256=material.digest(b"synthetic dual fault"),
                   run_id="synthetic-dual-fault", build="synthetic control")
    result, _, _ = isolation.review(receipt, source, candidate, name)
    result.update(synthetic=True, receipt=receipt)
    return result


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
