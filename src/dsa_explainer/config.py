"""Runtime configuration. Everything that varies per machine lives in env vars / .env."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:  # dotenv is optional for pure-logic tests
    pass

MIN_TOTAL_SECONDS = 30.0   # hard requirement from the brief
LEAD_SECONDS = 0.4         # silence before narration starts in each clip
TAIL_SECONDS = 0.6         # hold after narration ends
RENDER_VERSION = "1"       # bump when drawing code changes, to invalidate the clip cache


@dataclass(frozen=True)
class Profile:
    name: str
    width: int
    height: int
    fps: int


PROFILES = {
    "dev": Profile("dev", 854, 480, 15),
    "final": Profile("final", 1280, 720, 24),
}


def active_profile() -> Profile:
    name = os.environ.get("DSA_PROFILE", "dev")
    if name not in PROFILES:
        raise ValueError(f"DSA_PROFILE must be one of {list(PROFILES)}, got {name!r}")
    return PROFILES[name]


def root() -> Path:
    return Path(os.environ.get("DSA_HOME", Path.cwd())).resolve()


def cache_dir(*parts: str) -> Path:
    p = root().joinpath("cache", *parts)
    p.mkdir(parents=True, exist_ok=True)
    return p


def workspace_dir(name: str) -> Path:
    p = root() / "workspace" / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def piper_model() -> Path:
    return Path(os.environ.get("PIPER_MODEL", "models/en_US-lessac-medium.onnx"))


def gemini_model() -> str:
    return os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
