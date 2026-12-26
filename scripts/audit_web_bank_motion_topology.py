"""Check connectivity and moving-pin separation for the selected synthetic bank."""
import hashlib
import json

from scripts import audit_workcell_topology as topology
from scripts import bound_web_pin_pair_sweep as pair
from scripts import plan_web_bushing_bank as bank
from scripts.bound_web_workcell_static_sweep import rigid_scene


def connectivity(comparison, names):
    if comparison["missing_nodes"] or comparison["added_nodes"]:
        return False
    if set(comparison["changed_nodes"]) != set(names):
        return False
    for change in comparison["changed_nodes"].values():
        a, b = change["source"], change["candidate"]
        if any(a[k] != b[k] for k in ("components", "boundary_edges", "nonmanifold_edges",
                                      "degenerate_triangles")):
            return False
    return True


def audit():
    source, manifest = bank.choose.export.candidate()
    candidate = bank.build(source, 12)
    rigid_scene(candidate)
    comparison = topology.compare(candidate)
    if hashlib.sha256(topology.SOURCE.read_bytes()).hexdigest() != comparison["source_sha256"]:
        raise ValueError("Static topology source identity mismatch")
    sweep = pair.bound(candidate, 4)
    if sweep.get("supplied_sha256") != comparison["candidate_sha256"]:
        raise ValueError("Sweep identity mismatch")
    return dict(schema="daedalus.web_bank_motion_topology.v1",
                source_sha256=manifest["glb_sha256"],
                topology_reference_sha256=comparison["source_sha256"],
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                source_nodes=comparison["source_nodes"], candidate_nodes=comparison["candidate_nodes"],
                changed_nodes=comparison["changed_nodes"],
                connectivity_pass=connectivity(comparison, bank.NAMES[:12]),
                pin_pair=sweep,
                scope="Welded per-node connectivity and linear moving-pin surface separation only. "
                      "Static clearance is reported separately. Containment and contact are unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
