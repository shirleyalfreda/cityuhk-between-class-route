"""Focused tests for source integrity, normalization, and case validation."""

import copy
import datetime as dt
import importlib.util
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import 写入数据脚本 as importer


class ImportParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workbook = importer.DEFAULT_WORKBOOK
        cls.m2_dir = importer.DEFAULT_M2_DIR
        cls.data = importer.load_input(cls.workbook, cls.m2_dir)

    def test_room_and_floor_normalization_preserves_meaningful_hyphens(self):
        self.assertEqual(importer.room_key(" LT-2 "), "LT2")
        self.assertEqual(importer.room_key("UG-101"), "UG-101")
        self.assertEqual(importer.room_key("15-231"), "15-231")
        self.assertEqual(importer.floor_key("Fourth Floor"), "4")
        self.assertEqual(importer.floor_key("15F"), "15")
        self.assertEqual(importer.floor_key("UG"), "UG")
        with self.assertRaises(ValueError):
            importer.floor_key("unrecognized floor")

    def test_out_of_scope_location_and_unknown_steps_are_not_fabricated(self):
        meeting = self.data["meetings"]["M021"]
        self.assertEqual((meeting["building"], meeting["room"], meeting["venue_id"]), ("ICP", "UG-101", None))
        edge = next(row for row in self.data["csvs"]["route_edges.csv"] if row["edge_id"] == "EDGE-0001")
        self.assertEqual(edge["has_steps"], "unknown")

    def test_workbook_hash_mismatch_is_rejected(self):
        with mock.patch.object(importer, "digest_file", return_value="0" * 64):
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                importer.load_input(self.workbook, self.m2_dir)

    def test_environment_and_cli_input_paths(self):
        workbook = self.workbook.parent / ".." / self.workbook.parent.name / self.workbook.name
        m2_dir = self.m2_dir / ".." / self.m2_dir.name
        with mock.patch.dict(os.environ, {
            "M3_WORKBOOK": str(workbook), "M3_M2_DIR": str(m2_dir),
        }):
            spec = importlib.util.spec_from_file_location(
                "importer_path_test", ROOT / "scripts" / "写入数据脚本.py"
            )
            configured = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(configured)
            self.assertEqual(configured.DEFAULT_WORKBOOK, workbook)
            self.assertEqual(configured.DEFAULT_M2_DIR, m2_dir)
            with mock.patch.object(configured, "import_batch") as write, \
                    mock.patch.object(sys, "argv", ["import"]):
                self.assertEqual(configured.main(), 0)
            self.assertEqual(write.call_args[0][0]["input_sha"], self.data["input_sha"])

            with mock.patch.object(configured, "DEFAULT_WORKBOOK", ROOT / "missing.xlsx"), \
                    mock.patch.object(configured, "DEFAULT_M2_DIR", ROOT / "missing"), \
                    mock.patch.object(configured, "import_batch") as write, \
                    mock.patch.object(sys, "argv", [
                        "import", "--workbook", str(self.workbook), "--m2-dir", str(self.m2_dir),
                    ]):
                self.assertEqual(configured.main(), 0)
            self.assertEqual(write.call_args[0][0]["input_sha"], self.data["input_sha"])

    def test_invalid_candidate_path_is_rejected(self):
        case = copy.deepcopy(self.data["snapshots"]["C001"])
        case["candidate_node_path"] = "NODE-0073;NODE-NONEXISTENT;NODE-0074"
        edges = {(r["from_node_id"], r["to_node_id"]): r
                 for r in self.data["csvs"]["route_edges.csv"]}
        with self.assertRaisesRegex(ValueError, "missing directed edge"):
            importer.validate_case_snapshot(
                case, self.data["meetings"]["M014"], self.data["meetings"]["M022"],
                edges, self.data["model"]
            )

    def test_date_with_nonmidnight_time_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "unexpected time"):
            importer.as_date(dt.datetime(2026, 8, 31, 1, 0), "test")


if __name__ == "__main__":
    unittest.main()
