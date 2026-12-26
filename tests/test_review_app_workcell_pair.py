import hashlib
import unittest

from scripts.check_complex_workcell_bore_resolution import ROOT, PINS
from scripts.plan_app_workcell_pair import CASES
from scripts.review_app_workcell_pair import review


class PairReviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs = {name: (ROOT / name).read_bytes() for name in CASES}
        cls.receipts = [
            dict(file=name, source_sha256=PINS[name], run_id=f"local-control-{i}",
                 settings_sha256="a" * 64, build="synthetic-control",
                 status="completed", output_sha256=hashlib.sha256(cls.outputs[name]).hexdigest(),
                 output_verified=True, measurement_complete=True)
            for i, name in enumerate(CASES)
        ]

    def test_identity_controls(self):
        result = review(self.receipts, self.outputs, include_tilt=True, include_ellipse=True,
                        include_camera=True, include_topology=True, include_colors=True, include_materials=True)
        self.assertFalse(result["service_provenance_verified"])
        for case in result["cases"]:
            self.assertEqual(case["unresolved_nodes"], [])
            self.assertEqual(case["changed_decisions"], 0)
            self.assertAlmostEqual(case["maximum_absolute_delta_um"], 0)
            self.assertEqual(case["tilt"]["unresolved_sections"], [])
            self.assertTrue(all(r["changed_bound_sign"] == 0 and r["maximum_absolute_delta_um"] == 0
                                for r in case["tilt"]["summaries"]))
            self.assertEqual(case["ellipse"]["unresolved_sections"], [])
            self.assertTrue(all(r["changed_sign"] == 0 and r["maximum_metric_delta_um"] == 0
                                for r in case["ellipse"]["summaries"]))
            for row in case["camera"]["rows"]:
                self.assertTrue(all(k.split("_to_")[0] == k.split("_to_")[1]
                                    for k in row["transitions"]))
            self.assertEqual(case["colors"]["changed_points"], 0)
            self.assertEqual(case["colors"]["unassessed_nodes"], [])
            self.assertEqual(case["colors"]["missing_nodes"], [])
            self.assertEqual(case["pbr_factors"]["changed_nodes"], [])
            self.assertEqual(case["materials"]["changed_nodes"], [])
            self.assertEqual(case["materials"]["unassessed_nodes"], [])
            self.assertTrue(all(r["changed_color_rays"] == 0 for r in case["camera_colors"]))
            self.assertEqual(case["topology"]["missing_nodes"], [])
            self.assertEqual(case["topology"]["changed_surface_nodes"], [])

    def test_reject_mismatched_output_and_settings(self):
        outputs = dict(self.outputs)
        outputs[CASES[1]] = outputs[CASES[0]]
        with self.assertRaisesRegex(ValueError, "match its receipt"):
            review(self.receipts, outputs)
        receipts = [dict(row) for row in self.receipts]
        receipts[1]["settings_sha256"] = "b" * 64
        with self.assertRaisesRegex(ValueError, "settings differ"):
            review(receipts, self.outputs)

    def test_reject_incomplete_pair(self):
        with self.assertRaisesRegex(ValueError, "completed manual receipts"):
            review(self.receipts[:1], self.outputs)
