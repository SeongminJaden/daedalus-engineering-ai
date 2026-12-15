"""Stress-test one archived peak increase under unequal roller stiffness."""
import json
from itertools import product
from pathlib import Path

import numpy as np

from scripts.check_force_channels import force_grid, scaled_forces


def study(data):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    prior = read("peaks-13")
    case = max((w for w in prior["comparisons"]["WWW"]["extrema"] if w["metric"]=="peak"),
               key=lambda w:w["delta"])
    ratios = list(product((.99,1.1,1.21),repeat=3))
    def solve(lanes,settings,levels):
        return [scaled_forces(lanes,dict(settings,stiffness_ratios=k),1.) for k in levels]

    command = read("roller-persistence")["command_deg"]
    _,ticks,loads = force_grid(data,ratios,(command,None),center=prior["center"],
                               phase_pairs=[case["phase_deg"]],evaluate=solve)
    angles = ticks[0]/1000
    a,b = (loads[key][0,0] for key in ("source","decoded"))
    for values,key in ((a,"source"),(b,"candidate")):
        np.testing.assert_allclose(values[angles==case["angle_deg"],ratios.index((1.1,)*3)][0],
                                   case[key],atol=1e-10,rtol=0)
    left,right = a.max(axis=-1),b.max(axis=-1)
    delta = right-left
    def witness(i,j,k):
        return dict(angle_deg=angles[i],source_k=ratios[j],web_k=ratios[k],
                    source=a[i,j].tolist(),web=b[i,k].tolist(),delta=right[i,k]-left[i,j])

    def matched(index):
        i,j = np.unravel_index(index,delta.shape)
        return witness(i,j,j)

    i = (right.min(axis=1)-left.max(axis=1)).argmin()
    return dict(job=prior["job"],center=prior["center"],phase_deg=case["phase_deg"],
                matched_count=int(delta.size),minimum=matched(delta.argmin()),maximum=matched(delta.argmax()),
                independent_minimum=witness(i,left[i].argmax(),right[i].argmin()),
                max_source=left.max(),min_web=right.min(),
                rows=[dict(ratios=k,minimum=delta[:,j].min(),maximum=delta[:,j].max(),
                           web_only_over_40=int(((right[:,j]>.4)&(left[:,j]<=.4)).sum()))
                      for j,k in enumerate(ratios)])


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
