"""End to end: topic -> verified plan -> quiz -> audio -> clips -> final MP4."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .config import LEAD_SECONDS, MIN_TOTAL_SECONDS, TAIL_SECONDS, active_profile, cache_dir, workspace_dir
from .planner.llm import get_client
from .planner.planner import load_plan, plan_lesson, save_plan
from .quiz import generate_quiz, polish_questions, verify_quiz
from .renderer.assemble import concat, probe_duration
from .renderer.render_clip import mux_audio, render_video_only
from .renderer.spec import build_specs, spec_hash
from .revision import RevisionError, changed_scenes, revise
from .schema import LessonPlan, Quiz
from .verifier import assert_plan
from .voice import align, synthesize


class TooShort(RuntimeError):
    pass


@dataclass
class BuildReport:
    output: Path
    duration: float
    rendered: list[str] = field(default_factory=list)
    cached: list[str] = field(default_factory=list)


def slug(topic: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")[:48] or "lesson"


def build_video(plan: LessonPlan, quiz: Quiz | None, out: Path, log: Callable[[str], None] = print) -> BuildReport:
    assert_plan(plan)                                   # never render an unverified plan
    if quiz is not None:
        errs = verify_quiz(quiz)
        if errs:
            raise RuntimeError("quiz failed verification: " + "; ".join(errs))
    profile = active_profile()
    specs = build_specs(plan, quiz)
    log(f"profile={profile.name} {profile.width}x{profile.height}@{profile.fps}fps, {len(specs)} clips")

    for i, s in enumerate(specs, 1):                    # audio first: it drives all timing
        wav, dur = synthesize(s["narration"], s["speed"])
        s["_wav"] = str(wav)
        s["duration"] = align(LEAD_SECONDS + dur + TAIL_SECONDS + s["extra_pause"], profile.fps)
        log(f"[audio {i}/{len(specs)}] {s['id']}: {dur:.1f}s speech")
    total = sum(s["duration"] for s in specs)
    if total < MIN_TOTAL_SECONDS:
        raise TooShort(f"video would be {total:.1f}s; the minimum is {MIN_TOTAL_SECONDS:.0f}s. Add more scenes.")

    report = BuildReport(out, total)
    clips: list[Path] = []
    for i, s in enumerate(specs, 1):
        wav = Path(s.pop("_wav"))
        clip = cache_dir("clips") / f"{spec_hash(s, profile)}.mp4"
        if clip.exists():
            report.cached.append(s["id"])
            log(f"[clip {i}/{len(specs)}] {s['id']} {s['title']}: cached")
        else:
            log(f"[clip {i}/{len(specs)}] {s['id']} {s['title']}: rendering")
            raw = clip.with_suffix(".raw.mp4")
            render_video_only(s, profile, raw)
            mux_audio(raw, wav, clip)
            raw.unlink(missing_ok=True)
            report.rendered.append(s["id"])
        clips.append(clip)
    concat(clips, out)
    report.duration = probe_duration(out) or total
    log(f"done: {out} ({report.duration:.1f}s; rendered {len(report.rendered)}, cached {len(report.cached)})")
    return report


def build_from_topic(topic: str, level: str, workdir: Path | None = None, offline: bool = False,
                     log: Callable[[str], None] = print) -> tuple[Path, BuildReport]:
    workdir = workdir or workspace_dir(slug(topic))
    workdir.mkdir(parents=True, exist_ok=True)
    client = None if offline else get_client()
    plan = plan_lesson(topic, level, client=client, use_llm=not offline, log=log)
    quiz = generate_quiz(plan)
    if client is not None:
        quiz = polish_questions(quiz, client)
        if verify_quiz(quiz):  # polish can only change wording, but double check
            quiz = generate_quiz(plan)
    save_plan(plan, workdir / "plan.json")
    (workdir / "quiz.json").write_text(quiz.model_dump_json(indent=2), encoding="utf-8")
    return workdir, build_video(plan, quiz, workdir / "output.mp4", log)


def revise_workdir(workdir: Path, instruction: str, offline: bool = False,
                   log: Callable[[str], None] = print) -> BuildReport:
    plan = load_plan(workdir / "plan.json")
    quiz = Quiz.model_validate_json((workdir / "quiz.json").read_text(encoding="utf-8"))
    client = None if offline else get_client()
    new_plan, patches = revise(plan, instruction, client)
    todo = changed_scenes(plan, new_plan, quiz)
    log(f"revision: {len(patches)} patch(es); scenes to re-render: {', '.join(todo) or 'none'}")
    save_plan(new_plan, workdir / "plan.json")
    return build_video(new_plan, quiz, workdir / "output.mp4", log)


__all__ = ["build_video", "build_from_topic", "revise_workdir", "BuildReport", "TooShort", "RevisionError", "slug"]
