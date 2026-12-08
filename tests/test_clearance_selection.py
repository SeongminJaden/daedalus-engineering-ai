import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from scripts import select_clearance_mesh as selector


class ClearanceSelectionTest(unittest.TestCase):
    def test_duplicate_paths_and_refusals(self):
        archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/flange-budget-001.zip"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with zipfile.ZipFile(archive) as package:
                for name in ("protocol.json", "source.glb", "1328.glb", "2800.glb", "3200.glb"):
                    package.extract(name, root)
            shutil.copy(root / "3200.glb", root / "copy.glb")
            cases = [
                (["3200", "copy", "1328", "2800", "missing"], 0, 3),
                (["1328", "1328", "2800"], 2, 2),
            ]
            for names, status, unique in cases:
                paths = [str(root / (name + ".glb")) for name in names]
                argv = ["select", str(root / "protocol.json"), str(root / "source.glb"), *paths]
                output = io.StringIO()
                with self.subTest(names=names), patch.object(sys, "argv", argv), \
                        patch.object(selector, "measure", wraps=selector.measure) as measure, \
                        contextlib.redirect_stdout(output):
                    self.assertEqual(selector.main(), status)
                    self.assertEqual(measure.call_count, unique + 1)
                    report = json.loads(output.getvalue())
                    self.assertEqual(report["requested_count"], len(paths))
                    self.assertEqual(report["unique_file_count"], unique)
                    self.assertEqual([row["path"] for row in report["candidates"]], paths)
                    groups = report["paths_by_sha256"]
                    self.assertIn(paths[:2], groups.values())
                    if status == 0:
                        self.assertEqual(report["selected"]["path"], paths[0])
                    else:
                        self.assertIsNone(report["selected"])

    def test_dense_offsets_reject_shifted_gear_clearance_boundary(self):
        archive = (
            Path(__file__).resolve().parents[1]
            / "docs/physical_ai/clearance-comparison-001.zip"
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with zipfile.ZipFile(archive) as package:
                names = (
                    "gear/source.glb",
                    "gear/qem.glb",
                    "gear/direct.glb",
                    "gear/protocol.json",
                )
                for name in names:
                    (root / name.split("/")[-1]).write_bytes(package.read(name))
            protocol = json.loads((root / "protocol.json").read_text())
            protocol["offset_y_um"] = [index / 2 for index in range(61)]
            dense_protocol = root / "dense-protocol.json"
            dense_protocol.write_text(json.dumps(protocol))
            paths = [str(root / f"{name}.glb") for name in ("qem", "direct")]
            argv = ["select", str(dense_protocol), str(root / "source.glb"), *paths]
            output = io.StringIO()
            with patch.object(sys, "argv", argv), contextlib.redirect_stdout(output):
                self.assertEqual(selector.main(), 0)
            report = json.loads(output.getvalue())
            rows = {Path(row["path"]).name: row for row in report["candidates"]}
            self.assertEqual(Path(report["selected"]["path"]).name, "qem.glb")
            self.assertNotIn("reason", rows["qem.glb"])
            self.assertEqual(rows["direct.glb"]["reason"], "clearance_decision_changed")
