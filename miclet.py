#!/usr/bin/env python3
from pathlib import Path
from dotenv import load_dotenv
load_dotenv(Path(__file__).parent / ".env")

from loguru import logger
from miclet.config import validate_env
from miclet import storage
from miclet.app import run

if __name__ == "__main__":
    logger.info("Miclet starting up")
    validate_env()
    logger.info("OpenAI API key loaded")
    storage.ensure_recordings_dir()
    logger.info("Recordings dir: {}", storage.config.RECORDINGS_DIR)
    run()
