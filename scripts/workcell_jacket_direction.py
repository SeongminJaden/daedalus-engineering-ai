"""Compare direction and crop origin cues after one deletion and a landmark misread."""
from fractions import Fraction
from hashlib import sha256
import json

from scripts.workcell_jacket_joint_loss import ROOT, DELETION, views, overlap_radius, readings

SOURCE = "cd0ac5b92b96c720b7012e6572115873cfbd8c1622ae7f716bf7c7bbb8f220d1"


def compare(layout, centers, radius):
    rows = []
    for start in range(len(layout)-4):
        for word,_,x,local in views(layout[start:start+5],centers[start:start+5],5):
            ids = [start+i for i in local]
            rows.append((word,tuple(i%2 for i in ids),x,ids,start))
    modes = {"unknown":(False,False),"direction":(True,False),
             "start":(False,True),"both":(True,True)}
    result = {}
    for key,(direction,start) in modes.items():
        certain = clean = forward = 0
        witness = None
        for word,labels,x,ids,origin in rows:
            rivals = set()
            for other,alt,y,v,index in rows:
                if alt==labels or (direction and (ids[0]<ids[1])!=(v[0]<v[1])):
                    continue
                if start and origin!=index:
                    continue
                if overlap_radius(x,y)>radius:
                    continue
                rivals.update(readings(other))
                shared = readings(word)&readings(other)
                if shared and witness is None:
                    witness = dict(first=ids,second=v,first_code=word,second_code=other,
                                   shared_reading=min(shared),overlap_mm=float(overlap_radius(x,y)))
            resolved = not readings(word)&rivals
            certain += resolved
            forward += resolved and ids[0]<ids[1]
            clean += word not in rivals
        result[key] = dict(guaranteed=certain,forward=forward,reverse=certain-forward,
                           clean_resolved=clean,ambiguity=witness)
    return result


def study():
    raw = (ROOT/"workcell-jacket-joint-loss-v1.json").read_bytes()
    geom = (ROOT/"workcell-jacket-deletion-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE or sha256(geom).hexdigest()!=DELETION:
        raise ValueError("Unexpected joint-loss controls")
    centers = json.loads(geom)["centers_mm"]
    cases = []
    for case in json.loads(raw)["cases"]:
        for prior in case["tests"]:
            radius = prior["radius_mm"]
            modes = compare(case["layout"],centers,Fraction(str(radius)))
            if (modes["unknown"]["guaranteed"]!=prior["guaranteed_across_substitutions"]
                    or modes["unknown"]["clean_resolved"]!=prior["conditions"]["clean"]["resolved"]):
                raise ValueError("Unconditioned control changed")
            cases.append(dict(indices=case["indices"],radius_mm=radius,views=prior["views"],modes=modes))
    return dict(schema="daedalus.jacket_direction.v1",source_sha256=SOURCE,geometry_sha256=DELETION,
                cases=cases,scope="Five nominal strands. One missing detection and up to one landmark "
                "substitution. Direction identifies ascending or descending index order. Start gives "
                "the lowest original crop index before deletion. Neither cue identifies the lost slot. "
                "Unknown common translation and exact cues. Local synthetic fixtures only.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
