import json
import unittest

from scripts.audit_app_landmark_influence import FIXTURE, audit, controls


class LandmarkInfluenceTests(unittest.TestCase):
    def test_control_and_archive(self):
        result = controls()
        self.assertLess(result["identity"]["full_heldout_max_mm"], 2)
        self.assertGreater(result["shifted_anchor"]["full_heldout_max_mm"],
                           result["identity"]["full_heldout_max_mm"] + 5)
        self.assertEqual(result, json.loads((FIXTURE.parent / "app-landmark-influence-v1.json").read_bytes()))

    def test_heldout_does_not_fit(self):
        doc = json.loads(FIXTURE.read_bytes())
        baseline = audit(json.dumps(doc).encode())
        doc["landmarks"][-1]["reference"][0] += .1
        changed = audit(json.dumps(doc).encode())
        for a, b in zip(baseline["omissions"], changed["omissions"], strict=True):
            self.assertAlmostEqual(a["omitted_error_mm"], b["omitted_error_mm"])
        self.assertNotAlmostEqual(baseline["full_heldout_max_mm"], changed["full_heldout_max_mm"])

    def test_degenerate_omission_is_unresolved(self):
        doc = json.loads(FIXTURE.read_bytes())
        for i, row in enumerate(doc["landmarks"][:4]):
            row["reference"] = [float(i), float(i*i) if i == 3 else 0., 0.]
            row["observed"] = row["reference"].copy()
        result = audit(json.dumps(doc).encode())
        self.assertEqual(result["omissions"][3]["status"], "unresolved")

    def test_requires_four_anchors(self):
        doc = json.loads(FIXTURE.read_bytes())
        doc["landmarks"][3]["split"] = "heldout"
        with self.assertRaises(ValueError):
            audit(json.dumps(doc).encode())


if __name__ == "__main__":
    unittest.main()
