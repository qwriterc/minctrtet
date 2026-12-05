import unittest

from factory import characters
from factory.audio import rhubarb, tts
from factory.music import openverse


class TtsTests(unittest.TestCase):
    def test_short_text_is_one_chunk(self):
        self.assertEqual(tts.split_text("Pip wakes up."), ["Pip wakes up."])

    def test_long_text_splits_on_sentences_and_keeps_every_word(self):
        text = " ".join(["The valley is quiet before sunrise."] * 12)
        chunks = tts.split_text(text)
        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(c) <= tts.MAX_CHUNK for c in chunks))
        self.assertEqual(len(" ".join(chunks).split()), len(text.split()))

    def test_one_oversized_sentence_is_hard_split(self):
        text = " ".join(["word"] * 120) + "."
        chunks = tts.split_text(text)
        self.assertTrue(all(len(c) <= tts.MAX_CHUNK for c in chunks))

    def test_cache_key_is_stable_and_text_sensitive(self):
        profile = tts.voice_profile("narrator")
        a = tts.cache_key("rev-1", "hello", profile)
        self.assertEqual(a, tts.cache_key("rev-1", "hello", profile))
        self.assertNotEqual(a, tts.cache_key("rev-1", "hello!", profile))
        self.assertNotEqual(a, tts.cache_key("rev-2", "hello", profile))

    def test_profile_changes_the_key(self):
        self.assertNotEqual(
            tts.cache_key("rev", "t", tts.voice_profile("a", seed=1)),
            tts.cache_key("rev", "t", tts.voice_profile("a", seed=2)),
        )


class RhubarbTests(unittest.TestCase):
    def test_cues_are_mapped_to_rig_shapes(self):
        rows = rhubarb.parse_cues({"mouthCues": [
            {"start": 0.0, "end": 0.2, "value": "X"},
            {"start": 0.2, "end": 0.5, "value": "C"},
        ]})
        self.assertEqual([r["shape"] for r in rows], ["mouth_closed_idle", "mouth_open_small"])

    def test_unknown_shape_falls_back_to_idle(self):
        rows = rhubarb.parse_cues({"mouthCues": [{"start": 0.0, "end": 0.1, "value": "Z"}]})
        self.assertEqual(rows[0]["shape"], "mouth_closed_idle")

    def test_unordered_or_empty_cues_are_rejected(self):
        with self.assertRaises(ValueError):
            rhubarb.parse_cues({"mouthCues": []})
        with self.assertRaises(ValueError):
            rhubarb.parse_cues({"mouthCues": [
                {"start": 0.5, "end": 0.8, "value": "A"},
                {"start": 0.1, "end": 0.3, "value": "B"},
            ]})


class MusicTests(unittest.TestCase):
    def test_licence_states(self):
        self.assertEqual(openverse.licence_state("cc0"), "allowed")
        self.assertEqual(openverse.licence_state("CC-BY"), "allowed")
        self.assertEqual(openverse.licence_state("by-nc"), "unknown")
        self.assertEqual(openverse.licence_state("cc-by-nc"), "denied")

    def test_unusable_without_source_page(self):
        self.assertFalse(openverse.usable({"license": "cc0", "foreign_landing_url": ""}))
        self.assertTrue(openverse.usable({"license": "cc0", "foreign_landing_url": "https://example.org/x"}))

    def test_pick_skips_denied_and_builds_credit(self):
        results = [
            {"id": "1", "license": "cc-by-nc", "creator": "A",
             "foreign_landing_url": "https://example.org/1"},
            {"id": "2", "license": "cc-by", "creator": "B",
             "foreign_landing_url": "https://example.org/2"},
        ]
        chosen, credit = openverse.pick(results, "2026-12-05")
        self.assertEqual(chosen["id"], "2")
        self.assertEqual(credit["license"], "cc-by")
        self.assertEqual(credit["source"], "https://example.org/2")


class CharacterLibraryTests(unittest.TestCase):
    def test_library_lists_original_characters(self):
        self.assertIn("pip", characters.available())

    def test_load_returns_contract_fields(self):
        data = characters.load("pip")
        for key in characters.REQUIRED:
            self.assertIn(key, data)

    def test_missing_character_raises(self):
        with self.assertRaises(FileNotFoundError):
            characters.load("nobody")


if __name__ == "__main__":
    unittest.main()
