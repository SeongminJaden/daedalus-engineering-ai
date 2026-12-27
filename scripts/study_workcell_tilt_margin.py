"""Control tilt-transition review on a subdivided and contracted bushing."""
import json

from scripts import review_workcell_tilt_margin as tilt
from scripts import audit_app_input_limits as app_limits
from scripts import estimate_app_input_payload as app_payload
from scripts import study_workcell_bore_section_control as bore
from scripts import study_workcell_surface_retessellation as retess


def audit():
    source, _ = tilt.sections.material.build()
    name = tilt.sections.material.texture.bank.NAMES[0]
    doc, binary = tilt.sections.material.parse(source)
    x = tilt.sections.material.binding(doc, binary, name)[0]
    v = x.reshape(-1, 3).astype(float)
    center = (v.min(axis=0)+v.max(axis=0))/2
    candidate = retess.retessellate(source, name)
    fault = bore.contract(candidate, name, center)
    rows = {}
    for label, blob in (("subdivided", candidate), ("contracted", fault)):
        report = tilt.compare(source, blob)
        dimensions = app_limits.inspect_glb(blob)
        document, _ = tilt.sections.material.parse(blob)
        payload = app_payload.payload(document, dimensions["image_dimensions"])
        rows[label] = dict(candidate_sha256=report["candidate_sha256"], directions=report["nodes"][name],
                           app_input=dict(triangles=dimensions["triangles"],
                                          texture_pixels=dimensions["texture_pixels"],
                                          below_reference_limits=dimensions["below_reference_limits"],
                                          hypothetical_payload_bytes=payload["hypothetical_payload_bytes"]))
    return dict(schema="daedalus.workcell_tilt_margin_control.v1", source_sha256=tilt.sections.material.digest(source),
                node=name, controls=rows, scope="One authored bushing, four azimuths. "
                "The contracted wall has initial interference. Local synthetic control only.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
