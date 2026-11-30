"""Turn a verified plan (+ quiz) into per-clip render specs and stable cache hashes.

A spec holds everything one clip needs, taken from the TRUE trace. The LLM's words only
appear as narration text; every state and event comes from the reference structures.
"""
from __future__ import annotations

import hashlib
import json
import re

from ..config import RENDER_VERSION, Profile, piper_model
from ..schema import LessonPlan, Quiz
from ..verifier.trace import run_plan

LETTERS = "ABCD"


def _spoken_option(o: str) -> str:
    return re.sub(r"\[([^\]]*)\]", r"the list \1", o)


def build_specs(plan: LessonPlan, quiz: Quiz | None) -> list[dict]:
    traces = run_plan(plan)
    specs: list[dict] = []
    total = len(plan.scenes)
    for i, (sc, tr) in enumerate(zip(plan.scenes, traces), 1):
        rec = tr.record
        specs.append({
            "id": sc.id, "kind": sc.kind, "title": sc.title, "narration": sc.narration,
            "speed": sc.speed, "structure": plan.structure, "before": rec.before, "after": rec.after,
            "events": rec.events, "result": rec.result, "step_label": f"Step {i} of {total}",
            "extra_pause": 0.0, "quiz": None,
        })
    if quiz:
        n = len(quiz.items)
        for qi, it in enumerate(quiz.items, 1):
            opts = " ".join(f"Option {LETTERS[i]}: {_spoken_option(o)}." for i, o in enumerate(it.options))
            ans = LETTERS[it.answer_index]
            qd = {"question": it.question, "options": it.options, "answer_index": it.answer_index,
                  "explanation": it.explanation}
            base = {"structure": plan.structure, "before": {}, "after": {}, "events": [], "result": None,
                    "speed": 1.0, "title": f"Quiz: question {qi} of {n}", "step_label": f"Quiz {qi}/{n}",
                    "quiz": qd}
            specs.append({**base, "id": f"q{qi}", "kind": "quiz_q",
                          "narration": f"Question {qi}. {it.question} {opts} Take a moment to think.",
                          "extra_pause": 3.0})
            specs.append({**base, "id": f"q{qi}a", "kind": "quiz_a",
                          "narration": f"The answer is option {ans}: {_spoken_option(it.options[it.answer_index])}. "
                                       f"{it.explanation}",
                          "extra_pause": 0.5})
    return specs


def spec_hash(spec: dict, profile: Profile) -> str:
    """Cache key for one clip. Independent of every other scene, so a revision to one
    scene changes exactly one hash."""
    core = {k: v for k, v in spec.items() if k != "duration"}
    payload = json.dumps(
        {"spec": core, "profile": [profile.name, profile.width, profile.height, profile.fps],
         "voice": piper_model().name, "render": RENDER_VERSION},
        sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()[:24]


def scene_hashes(plan: LessonPlan, quiz: Quiz | None, profile: Profile) -> dict[str, str]:
    return {s["id"]: spec_hash(s, profile) for s in build_specs(plan, quiz)}
