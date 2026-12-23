"""Paired terminal task success and gate coverage on nine authored local arch probes.

A tenth, unreachable negative control is reported separately. Abstentions carry
no motion result. Wall and payload scenarios reuse the same gate decision and
within-arm policy command. Across lengths the goals and deadlines are paired,
while seeds and commands remain design-specific. Reused synthetic held-out family.
"""
import json
import math

from . import embodiment_arch_issued_wall as source

SOURCE = "embodiment-arch-issued-wall-v1.json"
SHA = "97b4efe3f618a758dcc7e918feee83c9360ac335f6c2496527916e07957dae70"


def study():
    parent = source.fixed.load(SOURCE, SHA)
    tol = parent["protocol"]["goal_tolerance_m"]
    masses = parent["protocol"]["payloads_kg"]
    cases = []
    pairs = []
    for gauge in ("3", "3.5", "4"):
        for mass in masses:
            by_arm = []
            for arm in sorted(parent["pairs"], key=lambda p:p["forearm_change_m"]):
                targets = []
                design_hashes = set()
                for r in arm["rows"]:
                    target = {k:r[k] for k in ("name", "target_sha256", "goal_m", "gate", "response_sha256", "duration_s")}
                    target.update(terminal_error_m=None, goal_pass=None, trial_sha256=r.get("trial_sha256"),
                                  execution_status="abstained")
                    if r["gate"] == "abstained":
                        if r["walls"] is not None or r["response_sha256"] is not None:
                            raise ValueError("Abstention has a command or execution")
                    elif r["gate"] == "evaluated":
                        wall = r["walls"][gauge]
                        design_hashes.add(wall["design_sha256"])
                        s, = [s for s in wall["scenarios"] if s["payload_kg"] == mass]
                        e = s["execution"]
                        if e is None or e["failure"] is not None:
                            target.update(execution_status="unassessed" if e is None else "failed", failure=None if e is None else e["failure"])
                        else:
                            error = math.dist(r["goal_m"], e["terminal_tcp_m"])
                            passed = error <= tol
                            site = e["sites"][-1]
                            if (abs(error-site["error_m"]) > 1e-12 or passed != site["passes"]
                                    or site["time_s"] != r["duration_s"]):
                                raise ValueError("Archive terminal goal or clock differs")
                            target.update(terminal_error_m=error, goal_pass=passed, execution_status="completed")
                    else:
                        raise ValueError("Unknown gate status")
                    targets.append(target)
                design, = design_hashes
                local = [r for r in targets if r["name"] != "unreachable_control"]
                control, = [r for r in targets if r["name"] == "unreachable_control"]
                if len(local) != 9 or len({r["target_sha256"] for r in local}) != 9:
                    raise ValueError("Invalid local target roster")
                issued = sum(r["gate"] == "evaluated" for r in local)
                hits = sum(r["goal_pass"] is True for r in local)
                case = dict(forearm_change_m=arm["forearm_change_m"], design_sha256=design, pair_id=arm["pair_id"],
                            seed_sha256=arm["seed_sha256"], wall_mm=float(gauge), payload_kg=mass,
                            targets=local, negative_control=control, issued=issued, abstained=len(local)-issued,
                            observed_passes=hits, issued_pass_fraction=hits/issued if issued else None,
                            end_to_end_pass_fraction=hits/len(local))
                by_arm.append(case)
                cases.append(case)
            short, nominal = by_arm
            differences = []
            for s,n in zip(short["targets"], nominal["targets"], strict=True):
                if any(s[k] != n[k] for k in ("name", "target_sha256", "goal_m", "duration_s")):
                    raise ValueError("Target or time does not match")
                if s["terminal_error_m"] is not None and n["terminal_error_m"] is not None:
                    differences.append(dict(target_sha256=s["target_sha256"], name=s["name"],
                                            nominal_minus_short_error_m=n["terminal_error_m"]-s["terminal_error_m"]))
            pairs.append(dict(wall_mm=float(gauge), payload_kg=mass, paired_errors=differences))
    interactions = []
    for g in (3, 3.5, 4):
        lo, hi = [next(p for p in pairs if p["wall_mm"] == g and p["payload_kg"] == m) for m in (0., .25)]
        for a,b in zip(lo["paired_errors"], hi["paired_errors"], strict=True):
            if a["target_sha256"] != b["target_sha256"]:
                raise ValueError("Payload contrast target mismatch")
            interactions.append(dict(wall_mm=g,target_sha256=a["target_sha256"],name=a["name"],
                                     change_in_nominal_minus_short_error_m=b["nominal_minus_short_error_m"]-a["nominal_minus_short_error_m"]))
    return dict(schema="daedalus.arch_policy_coverage.v1", scope=__doc__, sources={SOURCE:SHA, **parent["sources"]},
                checkpoint_file_sha256=parent["checkpoint_file_sha256"], contract_sha256=parent["contract_sha256"],
                task=parent["task"], protocol=parent["protocol"], cases=cases, paired_length_errors=pairs,
                payload_250g_minus_0g_interactions=interactions)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
