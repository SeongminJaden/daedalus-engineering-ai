"""Attribute local WEB and APP control deviations without claiming service defects."""
import json

from scripts import app_gripper_engagement as engagement
from scripts import app_gripper_aperture as aperture
from scripts import build_app_gripper_evidence as app
from scripts import build_web_indexer_evidence as web
from scripts import web_indexer_fixture as fixture
from scripts import web_indexer_guard_clearance as clearance
from scripts import web_indexer_topology as topology


def web_diagnosis(packet):
    screens = packet["screens"]
    findings = {}
    for name in ("motion", "clearance", "topology"):
        screen = screens[name]
        findings[name] = screen["status"]
    camera = screens["camera"]
    if camera["status"] != "measured":
        findings["camera"] = dict(status="unresolved")
    else:
        changes = []
        for row in camera["samples"]:
            transitions = {k: v for k, v in row["transitions"].items()
                           if len(set(k.split("_to_"))) > 1}
            if transitions:
                changes.append(dict(time=row["time"], view=row["view"], transitions=transitions))
        findings["camera"] = dict(status="changed" if changes else "unchanged", samples=changes)
    return dict(source_sha256=packet["source_sha256"], supplied_sha256=packet["supplied_sha256"],
                findings=findings, scope="Local screen deviations only; camera transitions are sampled.")


def app_qualification(candidate, source=None):
    source = aperture.fixture() if source is None else source
    result = dict(schema="daedalus.app_gripper_qualification.v1",
                  source_sha256=aperture.digest(source), supplied_sha256=aperture.digest(candidate))
    try:
        packet = app.packet(candidate, source)
        height = engagement.compare(candidate, source)
        for screen in (packet["aperture"], height):
            if (screen["source_sha256"], screen["supplied_sha256"]) != (
                    result["source_sha256"], result["supplied_sha256"]):
                raise ValueError("Screen asset mismatch")
        def classify(rows):
            statuses = {row["status"] for row in rows}
            return ("unresolved" if "unresolved" in statuses else
                    "outside_screen" if "outside_screen" in statuses else "within_screen")
        result.update(aperture=classify(packet["aperture"]["sections"]),
                      height=classify(height["sections"]) if height["status"] == "measured" else "unresolved",
                      resource_delta=packet["resources"]["supplied_minus_source"])
    except (ValueError, KeyError, IndexError, TypeError, OSError) as exc:
        result.update(aperture="unresolved", height="unresolved", reason=str(exc))
    result["scope"] = "Local section and resource proxies only; no grasp stability or APP result."
    return result


def controls():
    source = fixture.fixture(guarded=True)
    jaw = aperture.fixture()
    return dict(schema="daedalus.beta_qualification_controls.v1",
                web={name: web_diagnosis(web.packet(blob, source)) for name, blob in (
                    ("identity", source), ("shifted_guard", clearance.moved_guard(source)),
                    ("open_guard", topology.open_guard(source)))},
                app={name: app_qualification(blob, jaw) for name, blob in (
                    ("identity", jaw), ("lifted_jaw", engagement.lifted_jaw(jaw)),
                    ("missing_tooth", aperture.fixture(omit_left_tooth=2)))})


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
