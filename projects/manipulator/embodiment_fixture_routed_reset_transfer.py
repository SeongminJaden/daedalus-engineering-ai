"""Can a fixture-conditioned design choice transfer to a different commissioning reset?"""
import json

from . import embodiment_grating_schedule_choice as archive

SOURCE = ("embodiment-four-cell-choice-v1.json",
          "195d04f57a04806fa4f323473537c0a9357e8f048e079c3623e5b358f4574be0")
FIXTURES = ("indicator","relay")
WALLS = ("3.60","3.66")


def partition(decision, reset):
    if reset not in ("original","yaw"):
        raise ValueError("Unknown reset")
    return {w:{f:decision["designs"][w]["cells"].get(reset+"_"+f) for f in FIXTURES} for w in WALLS}


def status(row):
    if not row or not row.get("trace_sha256") or not row.get("release_sha256"):
        return "unknown"
    return row["status"]


def seal(original, identities, caps):
    def affordable(fixtures):
        feasible = [w for w in WALLS if all(status(original[w][f])=="eligible" for f in fixtures)]
        return min(feasible,key=lambda w:(identities[w]["mass_kg"],w),default=None)
    fixed = affordable(FIXTURES)
    body = dict(fixed={f:fixed for f in FIXTURES},routed={f:affordable([f]) for f in FIXTURES},
                development_sha256=archive.digest(original), identities_sha256=archive.digest(identities), caps=caps)
    return dict(body=body,sha256=archive.digest(body))


def score(receipt, original, yaw):
    body = receipt["body"]
    if archive.digest(body)!=receipt["sha256"] or archive.digest(original)!=body["development_sha256"]:
        raise ValueError("Changed development evidence or decision")
    for key in ("release_sha256","trace_sha256"):
        groups = [{r[key] for wall in data.values() for r in wall.values() if r and r.get(key)} for data in (original,yaw)]
        if groups[0] & groups[1]:
            raise ValueError("Training and evaluation share a release or execution")
    result = {}
    for rule in ("fixed","routed"):
        scores = {}
        for f,w in body[rule].items():
            row = yaw[w][f] if w is not None else None
            scores[f] = dict(wall_mm=w,outcome=status(row) if w is not None else "abstained",evidence=row)
        result[rule] = dict(fixtures=scores,eligible=sum(s["outcome"]=="eligible" for s in scores.values()),denominator=len(FIXTURES))
    return result


def report(root=archive.ROOT):
    d = archive.read(root,SOURCE)
    sources = d["sources"]
    refs = {name:archive.read(root,(name,sha)) for name,sha in sources.items()}
    bridge = refs["embodiment-reset-fixture-contrasts-v1.json"]
    task = refs["embodiment-matched-clock-transfer-v1.json"]["comparison"]["development"]["task"]
    if (task["initial_state_sha256"] != bridge["original_reset_sha256"] or bridge["original_reset_sha256"]==bridge["yaw_reset_sha256"]
            or bridge["payload_kg"] != task["payload_kg"] or bridge["rates_hz"] != task["rates_hz"]):
        raise ValueError("Unmatched reset or task protocol")
    contexts = {}
    for name, scenario in d["scenarios"].items():
        decision = scenario["four_cell_decision"]
        original = partition(decision,"original")
        receipt = seal(original,d["identity"],decision["caps"])
        yaw = partition(decision,"yaw")
        contexts[name] = dict(receipt=receipt,scores=score(receipt,original,yaw))
    return dict(schema="daedalus.fixture_routed_reset_transfer.v1",sources=dict([SOURCE,*sources.items()]),
                goals_m=bridge["goals_m"],policy_sha256=task["policy_sha256"], payload_kg=task["payload_kg"],
                ticks=bridge["ticks"],rates_hz=task["rates_hz"],designs=d["identity"],
                selection_reset=bridge["original_reset_sha256"],evaluation_reset=bridge["yaw_reset_sha256"],contexts=contexts,
                scope="Retrospective reset holdout, same two registered fixture goals, policy and simulator. Each arm/reset release "
                "is shared across its fixture marks. Cap contexts reread the same eight traces. Routed choice assumes the fixture "
                "is known before choosing a design; it does not execute an arm change, a sequential batch or hardware.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
