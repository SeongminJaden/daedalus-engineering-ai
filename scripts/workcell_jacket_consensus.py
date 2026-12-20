"""One faulty reference in a synthetic three-landmark translation fit."""
from hashlib import sha256
from itertools import combinations, product
import json

from scripts.workcell_jacket_landmarks import ROOT, SHIFT, ERROR, estimate

SOURCE = "728514655973983c427d0bd8bacf68651a693f6dc4a59c8596e6d8bf08c45193"


def consensus(a,b,error):
    """Keep every translation supported by at least two references."""
    if len(a)!=3 or len(b)!=3:
        raise ValueError("Expected three references")
    spans = []
    for i,j in combinations(range(3),2):
        span = estimate((a[i],a[j]),(b[i],b[j]),error)
        if span is not None:
            spans.append(span)
    merged = []
    for lo,hi in sorted(spans):
        if merged and lo<=merged[-1][1]+1e-10:
            merged[-1] = merged[-1][0],max(merged[-1][1],hi)
        else:
            merged.append((lo,hi))
    return len(spans)==3,merged


def assess(offset):
    counts = dict(patterns=0,pair_rejected=0,pair_missed_truth=0,
                  three_rejected=0,three_missed_truth=0,consensus_missed_truth=0)
    def contains(span):
        return span[0]-1e-10<=SHIFT<=span[1]+1e-10
    for errors in product((-ERROR,ERROR),repeat=6):
        a = [40*i+errors[i] for i in range(3)]
        b = [40*i+SHIFT+errors[i+3] for i in range(3)]
        b[0] += offset
        pair = estimate((a[0],a[2]),(b[0],b[2]),ERROR)
        agree,spans = consensus(a,b,ERROR)
        counts["patterns"] += 1
        counts["pair_rejected"] += pair is None
        counts["pair_missed_truth"] += pair is not None and not contains(pair)
        counts["three_rejected"] += not agree
        counts["three_missed_truth"] += agree and any(abs(y-x-SHIFT)>2*ERROR+1e-10 for x,y in zip(a,b))
        counts["consensus_missed_truth"] += not any(map(contains,spans))
    return dict(offset_mm=offset,**counts)


def study():
    raw = (ROOT/"workcell-jacket-landmarks-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Landmark control changed")
    prior = json.loads(raw)
    if (prior["shift_mm"],prior["landmark_error_mm"])!=(SHIFT,ERROR):
        raise ValueError("Registration parameters changed")
    return dict(schema="daedalus.jacket_consensus.v1",source_sha256=SOURCE,
                shift_mm=SHIFT,landmark_error_mm=ERROR,landmarks_mm=[0,40,80],
                cases=[assess(d) for d in (0.,-.1,.1,-.2,.2,-.25,.25)],
                scope="Endpoint errors in six observations. Only the first reference in scan B is biased. "
                      "Misses count nonempty estimates excluding the true shift, before cable association.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
