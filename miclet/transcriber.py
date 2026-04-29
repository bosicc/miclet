from pathlib import Path

from loguru import logger
from openai import OpenAI

from miclet import config


def transcribe(wav_path: Path) -> str:
    logger.info("Sending {} to Whisper API", wav_path.name)
    client = OpenAI(api_key=config.OPENAI_API_KEY)
    with open(wav_path, "rb") as f:
        result = client.audio.transcriptions.create(
            model=config.WHISPER_MODEL,
            file=f,
            response_format="text",
        )
    text = result.strip() if isinstance(result, str) else result.text.strip()
    logger.info("Whisper returned: {!r}", text)
    return text
