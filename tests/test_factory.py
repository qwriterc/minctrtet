import json
import os
import shutil
import tempfile
import unittest

from factory import cli, contract
from factory.errors import Report
from factory.validators import brand, license, spatial, temporal
from factory.voxel.bbmodel import character_to_bbmodel
from factory.voxel.spec import build_character

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_demo():
    with open(os.path.join(ROOT, "scripts", "demo", "project.json"), encoding="utf-8") as fh:
        return json.load(fh)


class BrandTests(unittest.TestCase):
    def test_spaced_and_leet_forms_are_caught(self):
        self.assertTrue(brand.scan("M i n e - c r a f t build"))
        self.assertTrue(brand.scan("M1NECRAFT"))
        self.assertFalse(brand.scan("A courier crosses the ridge"))

    def test_gate_reports_error_on_character_name(self):
        project = load_demo()
        project["characters"][0]["name"] = "Creeper"
        report = Report()
        brand.check(project, report)
        self.assertFalse(report.ok)
        self.assertIn("E-BRAND-01", report.render())


class TemporalTests(unittest.TestCase):
    def test_overlapping_speech_is_rejected(self):
        project = load_demo()
        project["lines"][2]["start"] = 3.0
        report = Report()
        temporal.check(project, report)
        self.assertIn("E-TIME-06", report.render())

    def test_line_outside_every_shot_is_rejected(self):
        project = load_demo()
        project["lines"][0]["end"] = 20.0
        report = Report()
        temporal.check(project, report)
        self.assertIn("E-TIME-05", report.render())


class SpatialTests(unittest.TestCase):
    def test_two_characters_in_the_same_spot_are_rejected(self):
        project = load_demo()
        project["characters"][1]["position"] = list(project["characters"][0]["position"])
        report = Report()
        spatial.check(project, report)
        self.assertIn("E-SPACE-02", report.render())

    def test_character_outside_world_is_rejected(self):
        project = load_demo()
        project["characters"][0]["position"] = [40.0, 0.0]
        report = Report()
        spatial.check(project, report)
        self.assertIn("E-SPACE-01", report.render())


class LicenceTests(unittest.TestCase):
    def test_non_commercial_licence_is_rejected(self):
        project = load_demo()
        project["credits"] = [{
            "id": "music/loop", "author": "Someone", "license": "CC-BY-NC",
            "source": "https://example.org/a", "fetched": "2026-01-02",
        }]
        project["music"] = [{"asset": "music/loop", "start": 0.0, "end": 10.0, "gain_db": -18}]
        report = Report()
        license.check(project, report)
        self.assertIn("E-LIC-02", report.render())

    def test_music_without_credit_is_rejected(self):
        project = load_demo()
        project["music"] = [{"asset": "music/loop", "start": 0.0, "end": 10.0, "gain_db": -18}]
        report = Report()
        license.check(project, report)
        self.assertIn("E-LIC-07", report.render())


class VoxelTests(unittest.TestCase):
    def test_character_has_six_parts_and_ordered_boxes(self):
        project = load_demo()
        parts, palette = build_character(project["characters"][0])
        self.assertEqual(len(parts), 6)
        self.assertEqual(len(palette), 3)
        for part in parts:
            for lo, hi in zip(part["from"], part["to"]):
                self.assertLess(lo, hi)

    def test_bbmodel_document_matches_blockbench_expectations(self):
        project = load_demo()
        parts, palette = build_character(project["characters"][0])
        doc = character_to_bbmodel("Pip", parts, palette, "pip")
        self.assertEqual(doc["meta"]["model_format"], "free")
        self.assertEqual(len(doc["elements"]), len(parts))
        self.assertEqual(len(doc["outliner"]), len(parts))
        names = {e["name"] for e in doc["elements"]}
        self.assertIn("head", names)

    def test_every_face_carries_its_palette_texture(self):
        project = load_demo()
        parts, palette = build_character(project["characters"][0])
        doc = character_to_bbmodel("Pip", parts, palette, "pip")
        self.assertEqual(len(doc["textures"]), len(palette))
        for texture in doc["textures"]:
            self.assertTrue(texture["source"].startswith("data:image/png;base64,"))
        for element in doc["elements"]:
            for face in element["faces"].values():
                self.assertLess(face["texture"], len(doc["textures"]))


class ContractTests(unittest.TestCase):
    def test_changed_template_is_detected(self):
        tmp = tempfile.mkdtemp()
        try:
            src = os.path.join(ROOT, "template")
            dst = os.path.join(tmp, "template")
            shutil.copytree(src, dst)
            contract.lock(dst)
            report = Report()
            contract.verify(dst, report)
            self.assertTrue(report.ok, report.render())

            with open(os.path.join(dst, "style.tokens.json"), "a", encoding="utf-8") as fh:
                fh.write("\n")
            report = Report()
            contract.verify(dst, report)
            self.assertIn("E-CONTRACT-03", report.render())
        finally:
            shutil.rmtree(tmp)


class ChunkTests(unittest.TestCase):
    def test_chunks_cover_the_range_once_in_order(self):
        chunks = cli.frame_chunks(1, 10, 4)
        self.assertEqual(chunks, [(1, 4), (5, 8), (9, 10)])
        flat = [f for a, b in chunks for f in range(a, b + 1)]
        self.assertEqual(flat, list(range(1, 11)))

    def test_single_frame_and_exact_division(self):
        self.assertEqual(cli.frame_chunks(7, 7, 48), [(7, 7)])
        self.assertEqual(cli.frame_chunks(1, 6, 3), [(1, 3), (4, 6)])

    def test_full_animation_splits_without_gaps(self):
        chunks = cli.frame_chunks(1, 288, 48)
        self.assertEqual(len(chunks), 6)
        self.assertEqual(sum(b - a + 1 for a, b in chunks), 288)


if __name__ == "__main__":
    unittest.main()
