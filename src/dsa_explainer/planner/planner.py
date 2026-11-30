"""Lesson planner: topic + level -> validated, verified LessonPlan."""
from __future__ import annotations

import hashlib
import json
from typing import Callable

from pydantic import ValidationError

from ..config import cache_dir
from ..schema import LessonPlan, LLMPlan
from ..verifier import verify_plan
from . import prompts
from .templates import UnsupportedTopic, template_plan

MIN_WORDS = 90  # ~35 s of speech; the real 30 s check happens after TTS


def _cache_path(topic: str, level: str):
    h = hashlib.sha256(f"{topic.strip().lower()}|{level}".encode()).hexdigest()[:16]
    return cache_dir("plans") / f"{h}.json"


def plan_lesson(topic: str, level: str = "beginner", client=None, use_llm: bool = True,
                max_attempts: int = 3, log: Callable[[str], None] = print) -> LessonPlan:
    """Try Gemini (with verifier feedback loop), then fall back to the offline library."""
    cp = _cache_path(topic, level)
    if cp.exists() and use_llm:
        try:
            plan = LessonPlan.model_validate_json(cp.read_text(encoding="utf-8"))
            if not verify_plan(plan):
                log("planner: using cached plan")
                return plan
        except (ValidationError, ValueError):
            pass

    if use_llm and client is not None:
        feedback: list[str] | None = None
        for attempt in range(1, max_attempts + 1):
            log(f"planner: asking the LLM (attempt {attempt}/{max_attempts})")
            try:
                raw = client.generate(prompts.SYSTEM, prompts.planner_prompt(topic, level, feedback), LLMPlan)
                plan = raw.to_plan(topic, level)
            except (ValidationError, ValueError) as e:
                feedback = [f"schema/validation error: {e}"]
                continue
            except Exception as e:  # LLMUnavailable etc.
                log(f"planner: LLM unavailable ({e})")
                break
            errors = verify_plan(plan)
            words = sum(len(s.narration.split()) for s in plan.scenes)
            if not errors and words < MIN_WORDS:
                errors = [f"the lesson is too short ({words} words of narration); add scenes, aim for 150+ words"]
            if not errors:
                cp.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
                log("planner: LLM plan verified")
                return plan
            log(f"planner: verifier rejected the plan ({len(errors)} problem(s))")
            feedback = errors[:12]

    log("planner: using the offline lesson library")
    try:
        return template_plan(topic, level)
    except UnsupportedTopic:
        raise


def save_plan(plan: LessonPlan, path) -> None:
    path.write_text(plan.model_dump_json(indent=2), encoding="utf-8")


def load_plan(path) -> LessonPlan:
    return LessonPlan.model_validate(json.loads(path.read_text(encoding="utf-8")))
