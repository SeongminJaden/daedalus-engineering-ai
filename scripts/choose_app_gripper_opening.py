"""Select a sampled insertion opening for the illustrative gripper workpiece."""
import json

from scripts import app_gripper_aperture as aperture
from scripts import screen_app_gripper_workpiece as workpiece
from scripts.audit_app_gripper_function import compare as functional
from scripts.prepare_animated_slide import encode, parse

OPENINGS_MM = (0., .25, .5)
MIN_CLEARANCE_MM = .2


def opened(source, per_jaw_mm):
    if per_jaw_mm not in OPENINGS_MM:
        raise ValueError("Unregistered opening")
    doc, binary = parse(source)
    for name, sign in (("jaw-left", -1), ("jaw-right", 1)):
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        if any(k in node for k in ("matrix", "rotation", "scale", "translation")):
            raise ValueError("Expected identity jaw frame")
        node["translation"] = [sign * per_jaw_mm / 1000, 0, 0]
    return encode(doc, binary)


def audit():
    source = aperture.fixture()
    cases = {}
    for amount in OPENINGS_MM:
        blob = opened(source, amount)
        section = workpiece.screen(blob)
        screens = functional(blob, source)["screens"]
        worst = min(row["worst_width_clearance_mm"] for row in section["sections"])
        passed = (worst >= MIN_CLEARANCE_MM and section["all_sampled_engagement_pass"]
                  and screens["height"] == screens["faces"] == "within_screen")
        cases[str(amount)] = dict(sha256=section["sha256"], worst_clearance_mm=worst,
                                  engagement=section["all_sampled_engagement_pass"],
                                  functional_screens=screens, insertion_screen_pass=passed)
    eligible = [float(k) for k,r in cases.items() if r["insertion_screen_pass"]]
    return dict(schema="daedalus.app_gripper_opening_choice.v1",
                source_sha256=aperture.digest(source), per_jaw_options_mm=list(OPENINGS_MM),
                minimum_clearance_mm=MIN_CLEARANCE_MM, cases=cases,
                selected_per_jaw_mm=min(eligible, default=None),
                scope="Illustrative sampled insertion clearance only. The aperture screen measures "
                      "change from source and is not a gate for an intentional opening. No closing "
                      "stroke, grasp stability, joint travel or APP processing is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
