"""Render one clip: Manim in its own subprocess (low memory), then mux the narration audio."""
from __future__ import annotations

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from ..config import LEAD_SECONDS, Profile
from .assemble import run_ffmpeg

SCENES_FILE = Path(__file__).with_name("scenes.py")


class RenderError(RuntimeError):
    pass


def render_video_only(spec: dict, profile: Profile, out: Path) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="dsa_clip_"))
    try:
        spec_path = tmp / "spec.json"
        spec_path.write_text(json.dumps(spec), encoding="utf-8")
        cmd = [sys.executable, "-m", "manim", "render", str(SCENES_FILE), "ClipScene",
               "--renderer=cairo", "-r", f"{profile.width},{profile.height}", "--fps", str(profile.fps),
               "--format=mp4", "-o", "clip", "--media_dir", str(tmp / "media"),
               "--disable_caching", "-v", "WARNING", "--progress_bar", "none"]
        proc = subprocess.run(cmd, env={**os.environ, "SCENE_SPEC": str(spec_path), "PYTHONIOENCODING": "utf-8"},
                              capture_output=True, text=True)
        found = glob.glob(str(tmp / "media" / "**" / "clip.mp4"), recursive=True)
        if proc.returncode != 0 or not found:
            raise RenderError(f"Manim failed for scene {spec['id']}:\n{(proc.stderr or proc.stdout)[-1500:]}")
        shutil.copy(found[0], out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def mux_audio(video: Path, audio: Path, out: Path) -> None:
    """Delay the voice slightly, pad with silence, and stop at the end of the video."""
    delay = int(LEAD_SECONDS * 1000)
    run_ffmpeg(["-i", str(video), "-i", str(audio), "-map", "0:v", "-map", "1:a",
                "-af", f"adelay={delay}:all=1,apad", "-c:v", "copy", "-c:a", "aac", "-ar", "44100",
                "-ac", "1", "-shortest", str(out)])
