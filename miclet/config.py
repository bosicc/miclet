import os
from pathlib import Path

OPENAI_API_KEY: str = ""
WHISPER_MODEL = "whisper-1"
AGENT_MODEL = "gpt-4o"

RECORDINGS_DIR = Path("~/Library/Application Support/miclet/recordings").expanduser()
RETENTION_DAYS = 7

# Hotkey: Option+Z
# kVK_ANSI_Z = 0x06, kCGEventFlagMaskAlternate = 0x0080000
HOTKEY_KEYCODE = 0x06
HOTKEY_FLAGS_MASK = 0x0080000

# Recording mode: "push_to_talk" or "toggle"
RECORDING_MODE = "toggle"


def validate_env() -> None:
    global OPENAI_API_KEY
    key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not key:
        raise SystemExit(
            "ERROR: OPENAI_API_KEY environment variable is not set.\n"
            "Export it before running: export OPENAI_API_KEY=sk-..."
        )
    OPENAI_API_KEY = key
