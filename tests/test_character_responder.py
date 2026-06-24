import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ai.local_ai import CharacterResponder


class CharacterResponderTests(unittest.TestCase):
    def test_build_prompt_context_includes_character_identity(self):
        responder = CharacterResponder(enabled=False, character_name="Aldric")
        prompt = responder.build_prompt("Aldric", "Hello there")

        self.assertIn("Aldric", prompt)
        self.assertIn("Hello there", prompt)
        self.assertIn("roleplay", prompt.lower())

    def test_generate_reply_falls_back_when_disabled(self):
        responder = CharacterResponder(enabled=False, character_name="Aldric")
        reply = responder.generate_reply("Aldric", "Hello there")

        self.assertIsInstance(reply, str)
        self.assertTrue(reply)


if __name__ == "__main__":
    unittest.main()
