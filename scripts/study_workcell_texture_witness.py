"""Exercise texture-guided projection on a retessellated workcell control."""
import json

from scripts import review_workcell_texture_witness as review
from scripts import study_workcell_surface_retessellation as retess


def audit():
    source, _ = review.material.build()
    name = review.material.texture.bank.NAMES[0]
    candidate = review.coverage.fault(retess.retessellate(source, name))
    return review.review(source, candidate)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
