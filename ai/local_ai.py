import json
import os
from pathlib import Path
from typing import Optional


class CharacterResponder:
    def __init__(self, enabled: bool = False, character_name: str = "Character", model_path: Optional[str] = None):
        self.enabled = enabled
        self.character_name = character_name or "Character"
        self.model_path = model_path or os.getenv("LOCAL_AI_MODEL")

    def build_prompt(self, speaker: str, message: str) -> str:
        return (
            f"You are roleplaying as {self.character_name}. "
            f"The latest chat from {speaker} says: {message}. "
            "Reply in a short, in-character line that fits a fantasy RPG chat."
        )

    def generate_reply(self, speaker: str, message: str) -> str:
        if not self.enabled:
            return f"{self.character_name}: *listens attentively*"

        if not self.model_path:
            return f"{self.character_name}: *listens attentively*"

        try:
            import subprocess

            prompt = self.build_prompt(speaker, message)
            result = subprocess.run(
                [self.model_path, "--prompt", prompt],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
        except Exception:
            pass

        return f"{self.character_name}: *listens attentively*"
