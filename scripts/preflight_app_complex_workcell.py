"""Screen pinned complex workcells for an eventual desktop APP experiment."""
import json

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.estimate_app_input_payload import inspect


def audit():
    # Source manifest values are independently checked against the pinned GLB bytes.
    counts = (167370, 499146)
    rows = []
    for (name, sha), triangles in zip(PINS.items(),counts,strict=True):
        blob = (ROOT/name).read_bytes()
        case = dict(file=name,sha256=sha,bytes=len(blob),triangles=triangles)
        measured = inspect(case,blob,include_limits=True)
        payload = measured["hypothetical_payload_bytes"]
        rows.append(dict(**measured,glb_bytes=len(blob),one_copy_bytes=payload,
                         two_independent_copies_bytes=2*payload))
    return dict(schema="daedalus.app_complex_workcell_preflight.v1",cases=rows,
                host_verified=False,execution_verified=False,spending_authorized=False,
                scope="Packed accessor and RGBA8 full-mip payload model only. "
                      "No driver, allocator, application or runtime overhead is included. "
                      "Published input limits do not establish desktop eligibility or GPU fit.")


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,allow_nan=False))
