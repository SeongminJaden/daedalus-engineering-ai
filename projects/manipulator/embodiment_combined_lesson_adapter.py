"""Fit a command fallback on two registered teaching sets; evaluate fixed unseen translations."""
import itertools
import math
import json
import numpy as np
from scipy.spatial import ConvexHull
from . import embodiment_flange_circle_transfer as flange

io, relay = flange.io, flange.relay
ICO = relay.cap.indicator.MODEL
SHELL = relay.socket.previous.CURRICULUM
FLANGE = ("embodiment-flange-circle-transfer-v1.json","47213d4aa09527d9ba25749c94150d51dd76b4670e78c8247e6f19690e5cd06d")
BOBBIN = flange.BOBBIN


def planned_tests():
    origin=np.array([375,-210,175])/1000
    rows=[]
    for radius,sign in itertools.product((40,75,100),itertools.product((-1,1),repeat=3)):
        direction=np.array(sign)*[1,2,3]
        delta=radius/1000*direction/np.linalg.norm(direction)
        rows.append(dict(radius_mm=radius,sign=sign,tool_m=origin.tolist(),delta_m=delta.tolist(),goal_m=(origin+delta).tolist()))
    return rows


def fit(ico,shell):
    rows=[]
    teachers=[]
    for doc,count,teacher_key in ((ico,12,"source_teacher_sha256"),(shell,18,"teacher_sha256")):
        training=doc["training"]
        model=doc["model"]
        if (model["sha256"]!=io.digest(model["body"]) or model["body"]["plan"]["split"]!="synthetic_train"
                or len(training)!=count or model["body"]["training_sha256"]!=io.digest(training)):
            raise ValueError("Unverified synthetic training split")
        teachers.append(model["body"][teacher_key])
        rows.extend(training)
    if teachers[0]!=teachers[1] or shell["model"]["body"]["parent_sha256"]!=ico["model"]["sha256"]:
        raise ValueError("Different teachers or parent")
    x,y=(np.array([r[k] for r in rows]) for k in ("delta_m","label_m"))
    matrix,_,rank,_=np.linalg.lstsq(x,y,rcond=None)
    if rank!=3 or len(set(map(tuple,x)))!=30 or not np.allclose(x@matrix,y,atol=1e-12,rtol=0):
        raise ValueError("Degenerate or incompatible training observations")
    body=dict(schema="daedalus.combined_lessons.v1",matrix=matrix.tolist(),facets=ConvexHull(x).equations.tolist(),
              training_sha256=io.digest(rows),sources=dict((ICO,SHELL)),teacher_sha256=teachers[0],
              parent_sha256=ico["model"]["sha256"],training_count=len(rows))
    return dict(body=body,sha256=io.digest(body))


def audit():
    tests=planned_tests()
    protocol=dict(split="new synthetic command evaluation",cases=tests,
                  rule="All eight signed 1:2:3 directions at 40, 75, 100 mm; no replacement",
                  origin_mm=[375,-210,175],fixture_history=dict((FLANGE,BOBBIN)))
    protocol_sha=io.digest(protocol)
    ico,shell=map(io.pinned,(ICO,SHELL))
    model=fit(ico,shell)
    hist,train,query,_,policy,_,_=relay.socket.previous.registry()
    teacher=relay.sim.source.radial.bc.teacher()
    if (teacher["content_sha256"]!=model["body"]["teacher_sha256"] or policy["model_sha256"]!=ico["model"]["sha256"]):
        raise ValueError("Different scoring teacher or baseline")
    # Add both earlier rosters (including rejected goals) to the archived registry.
    previous=[]
    for ref in (BOBBIN,FLANGE):
        registration=io.pinned(ref)["registration"]
        if io.digest(registration["body"])!=registration["sha256"]:
            raise ValueError("Invalid development protocol")
        previous.extend(dict(goal_m=c["goal_m"],tool_m=r["tool_m"])
                        for c in registration["body"]["candidates"] for r in c["checks"])
    hist=relay.cap.parent.gate.prior.rack.ferrule.append_history(hist,previous)
    rows=[]
    for test in tests:
        tool,goal=test["tool_m"],test["goal_m"]
        spacing,=relay.cap.parent.gate.prior.rack.separation([goal],hist,train)
        delta_gap=min(math.dist(test["delta_m"],r["delta_m"]) for r in train)
        historical_delta_gap=min(math.dist(test["delta_m"],d) for d in hist[1])
        eligible=bool(spacing["eligible"] and min(delta_gap,historical_delta_gap)>=.004)
        results={}
        if eligible:
            base=query(tool,goal)
            target=np.array(tool)+teacher["gain"]*np.array(test["delta_m"])
            for name,adapter in (("frozen",None),("shell",shell["model"]),("combined",model)):
                act=base if adapter is None else relay.cap.indicator.previous.infer(adapter,base,tool,goal)
                cmd=act["command_m"]
                results[name]=dict(status=act["status"],branch=("registered_"+name+"_linear" if act is not base and cmd is not None
                                     else act.get("branch")),command_m=cmd,teacher_error_m=None if cmd is None else math.dist(cmd,target))
        rows.append(dict(test=test,spacing=spacing,training_delta_gap_m=delta_gap,historical_delta_gap_m=historical_delta_gap,
                         eligible=eligible,results=results))
    summary={}
    for name in ("frozen","shell","combined"):
        errs=[r["results"][name]["teacher_error_m"] for r in rows if r["eligible"] and r["results"][name]["command_m"] is not None]
        summary[name]=dict(issued=len(errs),max_issued_error_m=max(errs,default=None))
    return dict(schema="daedalus.combined_lesson_comparison.v1",protocol=protocol,protocol_sha256=protocol_sha,model=model,
                rows=rows,summary=summary,total=len(tests),eligible=sum(r["eligible"] for r in rows),
                exclusion_sha256=io.digest(hist),training_exclusion_sha256=io.digest(train),physical_execution=None,
                scope="Offline synthetic command interpolation against the same teacher used to label training. "
                      "New evaluation translations, shared teacher and upstream policy. No fitting on either previous fixture or test cases.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
