"""Apply a declared friction bound to an already receipt-bound local support review."""
import argparse
import json
import math
from pathlib import Path

from scripts.screen_workcell_friction_envelope import G, intersect
from scripts.screen_workcell_bushing_support import SOURCE, acceleration_direction
from scripts.bind_beta_evidence_receipt import sha


def review(packet, mu):
    intersect(None, mu)
    schema = packet.get("schema")
    if schema == "daedalus.web_high_detail_review.v1" and packet.get("track") == "web":
        identity = {k: packet[k] for k in ("run_id", "build", "settings_sha256", "source_sha256", "output_sha256")}
        track = "web"
    elif (schema == "daedalus.app_bound_workcell_pair.v1" and packet.get("status") == "declared_bound"
          and packet.get("blockers") == []):
        row = packet["support_receipt"]
        if row.get("file") != SOURCE:
            raise ValueError("Wrong APP support source")
        identity = {k: row[k] for k in ("run_id", "build", "settings_sha256", "source_sha256", "output_sha256",
                                       "cloud_session_id", "cloud_run_id", "cloud_receipt_sha256")}
        sha(identity["cloud_receipt_sha256"])
        track = "app"
    else:
        raise ValueError("Expected a bound WEB or APP workcell review")
    for k in ("source_sha256", "output_sha256", "settings_sha256"):
        sha(identity[k])
    support = packet["bushing_support"]
    if (support.get("source_sha256") != identity["source_sha256"]
            or support.get("candidate_sha256") != identity["output_sha256"]):
        raise ValueError("Support evidence does not match the receipt")
    direction = acceleration_direction(support.get("acceleration_direction_xz"))
    if direction is None:
        raise ValueError("Directional support evidence required")
    tipping = {k: support[k]["acceleration_interval_m_s2"] for k in ("source", "candidate")}
    for interval in tipping.values():
        if interval is None:
            continue
        lo, hi = interval["min_m_s2"], interval["max_m_s2"]
        if (isinstance(lo, bool) or not isinstance(lo, (int, float)) or not math.isfinite(lo) or lo < 0
                or (hi is not None and (isinstance(hi, bool) or not isinstance(hi, (int, float))
                                        or not math.isfinite(hi) or hi < lo))):
            raise ValueError("Invalid directional interval")
    combined = {k: intersect(v, mu) for k, v in tipping.items()}
    return dict(schema="daedalus.workcell_friction_packet.v1", track=track, identity=identity,
                direction_xz=direction.tolist(), friction_coefficient=mu, gravity_m_s2=G,
                tipping=tipping, combined=combined, evidence_authenticity_verified=False,
                spending_authorized=False, service_defect_established=False,
                scope="Declared receipt consistency only. Quasi-static rigid body with isotropic friction, "
                      "horizontal support and no fastening. Friction is assumed, not measured.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet", type=Path)
    p.add_argument("--mu", type=float, required=True)
    a = p.parse_args()
    if a.packet.stat().st_size > 16*1024*1024:
        p.error("Review packet exceeds size limit")
    print(json.dumps(review(json.loads(a.packet.read_bytes()), a.mu), indent=2, allow_nan=False))
