"""Command listener: records a short clip after a double clap, transcribes it,
and dispatches to a local action. Swap the COMMANDS table for Home Assistant
REST calls later without touching the recording/transcription code below.
"""

from __future__ import annotations

import logging
import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Callable

import sounddevice as sd
import speech_recognition as sr

log = logging.getLogger("voice_commands")

RECORD_SECONDS = 4.0
SAMPLE_RATE = 16000  # matches what Google Web Speech expects


def record_clip(
    seconds: float = RECORD_SECONDS,
    sample_rate: int = SAMPLE_RATE,
    device: int | None = None,
) -> Path:
    log.info("Listening for a command (%.1fs)...", seconds)
    frames = sd.rec(
        int(seconds * sample_rate),
        samplerate=sample_rate,
        channels=1,
        dtype="int16",
        device=device,
    )
    sd.wait()
    path = Path(tempfile.gettempdir()) / "jarvis_command.wav"
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(frames.tobytes())
    return path


def transcribe(path: Path) -> str:
    r = sr.Recognizer()
    with sr.AudioFile(str(path)) as source:
        audio = r.record(source)
    try:
        text = r.recognize_google(audio)
        log.info("Heard: %r", text)
        return text.lower()
    except sr.UnknownValueError:
        log.warning("Could not understand audio.")
        return ""
    except sr.RequestError as e:
        log.warning("Speech recognition service error: %s", e)
        return ""


# --- actions: replace these with Home Assistant REST calls once real devices exist ---


def _run(cmd: list[str]) -> None:
    subprocess.Popen(
        cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )


def _lock_screen() -> None:
    _run(["pmset", "displaysleepnow"])


def _sleep_mac() -> None:
    _run(["pmset", "sleepnow"])


def _mute() -> None:
    subprocess.run(["osascript", "-e", "set volume output muted true"])


def _unmute() -> None:
    subprocess.run(["osascript", "-e", "set volume output muted false"])


def _volume(level: int) -> None:
    subprocess.run(["osascript", "-e", f"set volume output volume {level}"])


def _open_app(name: str) -> None:
    _run(["open", "-a", name])


def _screenshot() -> None:
    path = Path.home() / "Desktop" / "jarvis_screenshot.png"
    _run(["screencapture", str(path)])


# Word (spoken alongside "open") -> actual app name to launch. Add more here as needed.
APP_ALIASES: dict[str, str] = {
    "spotify": "Spotify",
    "chrome": "Google Chrome",
    "cursor": "Cursor",
}

# Phrase substring -> action. First match wins, so specific phrases go before generic ones.
COMMANDS: list[tuple[str, Callable[[], None]]] = [
    ("lock", _lock_screen),
    ("sleep", _sleep_mac),
    ("unmute", _unmute),
    ("mute", _mute),
    ("volume up", lambda: _volume(80)),
    ("volume down", lambda: _volume(20)),
    ("screenshot", _screenshot),
]

# Dropped before matching so filler words don't break phrase/word matches
# ("open the spotify" still needs to hit "spotify").
_STOPWORDS = {"the", "a", "an", "please", "can", "could", "you", "to", "my"}


def _clean_words(text: str) -> list[str]:
    return [w for w in text.split() if w not in _STOPWORDS]


def execute(text: str) -> bool:
    """Return True if a command matched and ran."""
    words = _clean_words(text)
    cleaned = " ".join(words)

    if "open" in words:
        for name, app in APP_ALIASES.items():
            if name in words:
                log.info("Command matched: open %s", app)
                _open_app(app)
                return True

    for phrase, action in COMMANDS:
        if phrase in cleaned:
            log.info("Command matched: %r", phrase)
            action()
            return True

    log.info("No matching command for: %r", text)
    return False


def listen_and_execute(device: int | None = None) -> None:
    path = record_clip(device=device)
    text = transcribe(path)
    if text:
        execute(text)
