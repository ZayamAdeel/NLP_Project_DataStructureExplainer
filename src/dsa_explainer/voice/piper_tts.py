"""Local text to speech with Piper (CLI), with an on-disk cache keyed by text + speed + voice."""
from __future__ import annotations

import hashlib
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

from ..config import cache_dir, piper_model

_LETTERS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [
    "ay", "bee", "see", "dee", "ee", "eff", "gee", "aitch", "eye", "jay", "kay", "ell", "em",
    "en", "oh", "pee", "cue", "ar", "ess", "tee", "you", "vee", "double you", "ex", "why", "zee"]))


def speak_text(text: str) -> str:
    """Make narration TTS-friendly: node labels read as letters, O(n) as words, lists as 'the list'."""
    t = re.sub(r"O\(([^)]*)\)", lambda m: f"big oh of {m.group(1)}", text)
    t = re.sub(r"\[([^\]]*)\]", r"the list \1", t)

    def letter(m: re.Match) -> str:
        nxt = t[m.end():].lstrip()[:1]
        if m.group(1) in ("A", "I") and nxt.islower():
            return m.group(1)  # article / pronoun
        return _LETTERS[m.group(1)]

    t = re.sub(r"(?<![\w'])([A-Z])(?![\w'])", letter, t)
    return t.replace("->", " to ")


def wav_duration(path: Path) -> float:
    with wave.open(str(path), "rb") as w:
        return w.getnframes() / float(w.getframerate())


def align(seconds: float, fps: int) -> float:
    """Round up to a whole number of frames so audio and animation never drift."""
    return math.ceil(seconds * fps - 1e-9) / fps


def _command(speed: float, out: Path) -> list[str]:
    binary = os.environ.get("PIPER_BIN", "").strip()
    flavor = os.environ.get("PIPER_FLAVOR", "auto").lower()
    base = [binary] if binary else [sys.executable, "-m", "piper"]
    legacy = binary.lower().endswith(".exe") if binary else False
    if flavor == "legacy":
        legacy = True
    elif flavor == "new":
        legacy = False
    scale = f"{1.0 / speed:.3f}"
    model = str(piper_model())
    if legacy:  # standalone piper.exe
        return base + ["--model", model, "--output_file", str(out), "--length_scale", scale]
    return base + ["-m", model, "-f", str(out), "--length-scale", scale]  # piper-tts >= 1.3


def synthesize(text: str, speed: float = 1.0) -> tuple[Path, float]:
    """Return (wav path, duration seconds). Speed < 1 slows the voice (length_scale = 1/speed)."""
    spoken = speak_text(text)
    key = hashlib.sha256(f"{spoken}|{speed:.2f}|{piper_model().name}".encode()).hexdigest()[:20]
    out = cache_dir("audio") / f"{key}.wav"
    if not out.exists():
        tmp = out.with_suffix(".tmp.wav")
        proc = subprocess.run(_command(speed, tmp), input=spoken.encode("utf-8"),
                              capture_output=True)
        if proc.returncode != 0 or not tmp.exists():
            raise RuntimeError(f"Piper failed: {proc.stderr.decode(errors='replace')[-600:]}")
        tmp.replace(out)
    return out, wav_duration(out)
