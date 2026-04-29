import threading
from pathlib import Path
from typing import Optional

import numpy as np
import sounddevice as sd
import soundfile as sf
from loguru import logger

SAMPLE_RATE = 16000
CHANNELS = 1
DTYPE = "float32"


class Recorder:
    def __init__(self):
        self._frames: list[np.ndarray] = []
        self._stream: Optional[sd.InputStream] = None
        self._lock = threading.Lock()
        self._output_path: Optional[Path] = None
        self._amplitude: float = 0.0

    @property
    def amplitude(self) -> float:
        with self._lock:
            return self._amplitude

    def start_recording(self, output_path: Path) -> None:
        self._output_path = output_path
        self._frames = []
        self._amplitude = 0.0
        logger.debug("Opening audio stream at {}Hz mono", SAMPLE_RATE)
        self._stream = sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype=DTYPE,
            callback=self._callback,
        )
        self._stream.start()
        logger.debug("Audio stream started")

    def stop_recording(self) -> Optional[Path]:
        if not self._stream:
            logger.warning("stop_recording called but no stream is active")
            return None
        self._stream.stop()
        self._stream.close()
        self._stream = None
        with self._lock:
            self._amplitude = 0.0
            if not self._frames:
                logger.warning("No audio frames captured")
                return None
            audio = np.concatenate(self._frames, axis=0)
        duration = len(audio) / SAMPLE_RATE
        logger.debug("Captured {:.1f}s of audio ({} frames)", duration, len(audio))
        sf.write(str(self._output_path), audio, SAMPLE_RATE)
        logger.info("WAV written to {}", self._output_path)
        return self._output_path

    def _callback(self, indata: np.ndarray, frames: int, time, status):
        if status:
            logger.warning("Audio stream status: {}", status)
        with self._lock:
            self._frames.append(indata.copy())
            self._amplitude = float(np.sqrt(np.mean(indata ** 2)))
