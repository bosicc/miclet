from datetime import datetime, timedelta
from pathlib import Path

from miclet import config


def ensure_recordings_dir() -> None:
    config.RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)


def new_recording_path() -> Path:
    timestamp = datetime.now().strftime("%Y-%m-%dT%H%M%S")
    return config.RECORDINGS_DIR / f"{timestamp}.wav"


def cleanup_old_recordings() -> None:
    cutoff = datetime.now() - timedelta(days=config.RETENTION_DAYS)
    for wav in config.RECORDINGS_DIR.glob("*.wav"):
        if datetime.fromtimestamp(wav.stat().st_mtime) < cutoff:
            wav.unlink()
