"""Compare two sequential perturbations with a joint ramp at fixed endpoints."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.workcell_joint_contact import bracket, study as joint_study


def ordered(slack, normals, lever, span, delta, translation):
    joint = bracket(slack,normals,lever,span,delta,translation)
    final = span+delta
    c = span@final/(np.linalg.norm(span)*np.linalg.norm(final))
    s = (span[0]*final[1]-span[1]*final[0])/(np.linalg.norm(span)*np.linalg.norm(final))
    offset = (c-1)*lever+s*np.array([-lever[1],lever[0]])
    after_markers = slack-normals@offset
    after_shift = slack-normals@translation
    # A straight translation has affine gaps. The marker-only leg also needs
    # the interpolation remainder to exclude contact before the second leg.
    ratio = np.linalg.norm(delta)/(np.linalg.norm(span)-np.linalg.norm(delta))
    if min(slack.min(),after_markers.min()) <= 3*np.linalg.norm(lever)*ratio**2/8:
        raise ValueError("Cannot certify the marker-only leg")
    markers_first = bracket(after_markers,normals,lever,span,np.zeros(2),translation)
    translation_first = bracket(after_shift,normals,lever,span,delta,np.zeros(2))
    return dict(joint=joint,markers_first=markers_first,translation_first=translation_first)


def study(visual, *, candidate=False):
    report = joint_study(visual,candidate=candidate,solver=ordered)
    report.update(schema="daedalus.workcell_contact_order.v1",
                  scope="Joint scale applies to both offsets. Sequential scales refer to the second "
                        "leg only, with the first offset fixed at full amplitude. No timing model.")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("visual",type=Path)
    parser.add_argument("--candidate",action="store_true")
    args = parser.parse_args()
    print(json.dumps(study(args.visual.read_bytes(),candidate=args.candidate),indent=2,allow_nan=False))
