import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import keyboard

from dictionary_store import load_dictionary, save_dictionary
from keyboard_monitor import KeyboardMonitor
from text_matcher import TextMatcher


class DictionaryStoreTests(unittest.TestCase):
    def test_saves_and_loads_dictionary_with_unicode(self):
        dictionary = {"zażółć gęślą": "żółta gęś"}
        with tempfile.TemporaryDirectory() as temporary_directory:
            path = Path(temporary_directory) / "dictionary.json"
            save_dictionary(path, dictionary)
            self.assertEqual(load_dictionary(path), dictionary)


class SanitizeMessageTests(unittest.TestCase):
    def create_matcher(self, bad_words):
        return TextMatcher(bad_words)

    def test_replaces_multiword_phrase_and_preserves_surrounding_text(self):
        matcher = self.create_matcher({"skill issue": "competitive masterpiece"})
        self.assertEqual(
            matcher.sanitize_message("Well, SKILL issue!"),
            ("Well, competitive masterpiece!", True),
        )

    def test_prefers_longest_phrase_over_single_word_matches(self):
        matcher = self.create_matcher(
            {"noob": "experienced", "mid": "lane", "noob mid": "strategist"}
        )
        self.assertEqual(matcher.sanitize_message("noob mid"), ("strategist", True))

    def test_does_not_match_phrase_across_punctuation(self):
        matcher = self.create_matcher({"skill issue": "competitive masterpiece"})
        self.assertEqual(matcher.sanitize_message("skill, issue"), ("skill, issue", False))

    def test_supports_typo_in_a_multiword_phrase(self):
        matcher = self.create_matcher({"skill issue": "competitive masterpiece"})
        self.assertTrue(matcher.has_longer_phrase_prefix("skil"))
        self.assertEqual(
            matcher.sanitize_message("skil issue"),
            ("competitive masterpiece", True),
        )

    def test_keeps_existing_single_word_matching(self):
        matcher = self.create_matcher({"noob": "experienced veteran"})
        self.assertEqual(matcher.sanitize_message("noooob"), ("experienced veteran", True))


class KeyboardBufferTests(unittest.TestCase):
    def send_key(self, monitor, name):
        event = type("KeyboardEvent", (), {"event_type": keyboard.KEY_DOWN, "name": name})()
        return monitor.on_key_event(event)

    def test_waits_for_and_replaces_multiword_phrase_on_space(self):
        replacements = []
        matcher = TextMatcher({"skill issue": "competitive masterpiece"})
        monitor = KeyboardMonitor(
            "Target",
            matcher,
            on_replacement=lambda text, replacement: replacements.append((text, replacement)),
        )

        with patch.object(monitor, "is_target_window_active", return_value=True), \
                patch.object(monitor, "_replace_typed_text", return_value=True) as replace:
            for key in ("s", "k", "i", "l", "l", "space"):
                self.send_key(monitor, key)
            replace.assert_not_called()
            self.send_key(monitor, "space")
            for key in ("i", "s", "s", "u", "e", "space"):
                self.send_key(monitor, key)

        replace.assert_called_once_with("skill  issue", "competitive masterpiece")
        self.assertEqual(replacements, [("skill  issue", "competitive masterpiece")])
        self.assertEqual(monitor._current_text, "")
        self.assertFalse(monitor._waiting_for_phrase_word)


if __name__ == "__main__":
    unittest.main()
