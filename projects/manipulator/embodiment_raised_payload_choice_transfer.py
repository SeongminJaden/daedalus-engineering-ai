"""Score sealed two-load route choices on distinct archived independent triangular datums."""
import hashlib
import json

from . import embodiment_raised_triangle_payload_choice as route
from . import embodiment_triangular_paired_dataset as dataset

SOURCE_SHA="1c3e09579ef1074078c7e3140601d8c4382743f35305e42e03a0f3db00a1f26c"
TARGET_SHA="95d39885feb3f8fa30403387433a15cfd40174cca00baec47431402a0194c5a1"
ARCHIVE=route.ARCHIVE.with_name("embodiment-raised-payload-choice-transfer-v1.json")


def pinned(path,sha):
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=sha:
        raise ValueError("Source bytes differ from pin")
    return json.loads(raw)


def freeze(src):
    specifications={}
    for label,r in src["contexts"].items():
        caps=r["caps"]
        selected=route.choose(src["designs"],("125","150"),caps)
        if selected!=r["robust"]:
            raise ValueError("Cannot reproduce route choice")
        specifications[label]=dict(caps=caps,wall=selected["selected"])
    payload=dict(source_sha256=SOURCE_SHA,fixture_sha256=src["fixture_sha256"],model_sha256=src["model_sha256"],
                 choices=specifications,designs={w:{k:d[k] for k in ("mass_kg","design_sha256","start_sha256")}
                                                for w,d in src["designs"].items()})
    return dict(payload=payload,seal_sha256=route.fixture.digest(payload))


def score(seal,designs):
    p=seal["payload"]
    if route.fixture.digest(p)!=seal["seal_sha256"]:
        raise ValueError("Decision seal mismatch")
    contexts={}
    for name,spec in p["choices"].items():
        frozen=spec["wall"]
        fixed={w:dict(observed_125g=route.assess(d,("125",),spec["caps"]),
                      required_two_loads=route.assess(d,("125","150"),spec["caps"])) for w,d in designs.items()}
        contexts[name]=dict(frozen_wall=frozen,fixed_gauges=fixed,
                            frozen_result=fixed[frozen] if frozen else None,
                            policy_status=fixed[frozen]["observed_125g"]["status"] if frozen else "abstained")
    return contexts


def audit():
    src=pinned(route.ARCHIVE,SOURCE_SHA)
    seal=freeze(src)
    target=pinned(dataset.ARCHIVE,TARGET_SHA)
    dataset.validate(target)
    if target["policy_sha256"]!=src["model_sha256"] or target["limits"]!=src["original_limits"] or target["protocol"]!=dict(
            payload_kg=.125,ticks=24,controller_hz=32,plant_hz=256):
        raise ValueError("Unexpected target protocol")
    designs={}
    for w,base in src["designs"].items():
        ident=target["designs"][w]
        if (base["design_sha256"]!=ident["design_sha256"] or base["mass_kg"]!=ident["combined_mass_kg"]
                or base["start_sha256"]["125"]!=ident["start_sha256"]):
            raise ValueError("Design, mass or release differs")
        prior_goals={tuple(m["goal_m"]) for m in base["loads"]["125"]}
        prior_traces={m["trace_sha256"] for rows in base["loads"].values() for m in rows}
        rows=[]
        for row in sorted((r for r in target["rows"] if r["fixture"]=="triangular" and r["wall_mm"]==w),key=lambda r:r["site"]):
            o=row["outcome"]
            if (row["split"]!="development" or row["site"]!=len(rows) or row["task_id"]==src["fixture_sha256"]
                    or tuple(o["goal_m"]) in prior_goals or (o["trace_sha256"] and o["trace_sha256"] in prior_traces)):
                raise ValueError("Repeated task or trace or incorrect target split")
            v=o["metrics"]
            rows.append(dict(row_id=row["id"],site=row["site"],goal_m=o["goal_m"],status=o["status"],gates=o["gates"],
                             trace_sha256=o["trace_sha256"],metrics=None if v is None else dict(
                                 requested_nm=v["peak_requested_nm"],stress_pa=v["stress_pa"],tracking_m=v["error_m"])))
        designs[w]=dict(mass_kg=base["mass_kg"],design_sha256=base["design_sha256"],loads={"125":rows})
    return dict(schema="daedalus.raised_payload_choice_transfer.v1",selection=seal,target_sha256=TARGET_SHA,
                target_protocol=target["protocol"],target_scope="reused independent triangular marks; shared 125 g release",
                source_protocol=dict(ticks=16,order=src["order"],loads_g=[125,150]),designs=designs,contexts=score(seal,designs))


if __name__=="__main__":
    print(dataset.encoded(audit()),end="")
