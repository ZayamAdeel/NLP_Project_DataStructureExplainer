"""Revision control: natural language -> small validated patches -> only affected scenes change."""
from __future__ import annotations

import re
from typing import Literal

from pydantic import BaseModel

from ..planner import prompts
from ..planner.templates import rewrite_scene
from ..schema import LessonPlan, LLMNarration, LLMPatchList, Claim
from ..verifier import verify_plan
from ..verifier.check_plan import check_scene
from ..verifier.trace import run_plan


class RevisionError(Exception):
    pass


class Patch(BaseModel):
    kind: Literal["speed", "rewrite"]
    scene_ids: list[str]
    speed: float | None = None        # absolute speed
    speed_delta: float | None = None  # relative change
    level: Literal["beginner", "intermediate", "advanced"] | None = None


_STEPS = re.compile(r"steps?\s+((?:\d+)(?:\s*(?:,|and|to|through|-)\s*\d+)*)", re.I)
_SLOW = re.compile(r"\b(slow(?:er|ly)?|slow down|more slowly|take (?:it )?slower)\b")
_FAST = re.compile(r"\b(speed up|faster|quicker|quickly|hurry)\b")
_LEVELS = [
    ("beginner", re.compile(r"\b(beginners?|simple|simpler|simply|easy|easier|newbie|eli5|basic|layman)\b")),
    ("advanced", re.compile(r"\b(advanced|expert|technical|in[- ]depth|deeper|more detail(?:ed)?)\b")),
    ("intermediate", re.compile(r"\bintermediate\b")),
]


def parse_steps(text: str, n: int) -> list[int] | None:
    m = _STEPS.search(text)
    if not m:
        return None
    toks = re.findall(r"\d+|to|through|-|and|,", m.group(1), re.I)
    nums, i = [], 0
    while i < len(toks):
        if toks[i].isdigit():
            a = int(toks[i])
            if i + 2 < len(toks) and toks[i + 1].lower() in ("to", "through", "-") and toks[i + 2].isdigit():
                b = int(toks[i + 2])
                nums += list(range(min(a, b), max(a, b) + 1))
                i += 3
                continue
            nums.append(a)
        i += 1
    bad = [x for x in nums if not 1 <= x <= n]
    if bad:
        raise RevisionError(f"There is no step {bad[0]}; this lesson has steps 1 to {n}.")
    return sorted(set(nums))


def interpret(text: str, plan: LessonPlan, client=None) -> list[Patch]:
    t = text.lower().strip()
    n = len(plan.scenes)
    steps = parse_steps(t, n)
    ids = [plan.scenes[i - 1].id for i in steps] if steps else [s.id for s in plan.scenes]
    patches: list[Patch] = []
    slow, fast = _SLOW.search(t), _FAST.search(t)
    if slow and not fast:
        patches.append(Patch(kind="speed", scene_ids=ids, speed_delta=-0.25))
    elif fast and not slow:
        patches.append(Patch(kind="speed", scene_ids=ids, speed_delta=+0.25))
    for level, rx in _LEVELS:
        if rx.search(t):
            patches.append(Patch(kind="rewrite", scene_ids=ids, level=level))
            break
    if patches:
        return patches
    if client is not None:
        try:
            out = client.generate(prompts.PATCH_SYSTEM, f"Lesson has {n} steps. Request: {text}", LLMPatchList)
        except Exception as e:  # noqa: BLE001
            raise RevisionError(f"Could not interpret the request ({e})") from e
        for p in out.patches:
            sel = [plan.scenes[i - 1].id for i in p.step_numbers if 1 <= i <= n] or [s.id for s in plan.scenes]
            if p.kind == "speed":
                patches.append(Patch(kind="speed", scene_ids=sel, speed=p.speed))
            elif p.level in ("beginner", "intermediate", "advanced"):
                patches.append(Patch(kind="rewrite", scene_ids=sel, level=p.level))
        if patches:
            return patches
    raise RevisionError("I couldn't tell what to change. Try 'slow down step 4' or 'explain it for a beginner'.")


def _llm_rewrite(plan: LessonPlan, scene_id: str, level: str, client, traces):
    sc = plan.scene(scene_id)
    tr = next(t for t in traces if t.scene_id == scene_id)
    out = client.generate(prompts.NARRATION_SYSTEM,
                          prompts.rewrite_prompt(plan.structure, level, sc.op.label() if sc.op else sc.kind,
                                                 tr.record.facts, sc.narration), LLMNarration)
    new = sc.model_copy(update={"narration": out.narration,
                                "claims": [Claim(key=c.key, value=c.value) for c in out.claims]})
    return new if not check_scene(new, tr, plan.structure) else None


def apply_patches(plan: LessonPlan, patches: list[Patch], client=None) -> LessonPlan:
    """Return a NEW plan; the old one is untouched. Raises RevisionError if the result fails verification."""
    new = plan.model_copy(deep=True)
    index = {s.id: i for i, s in enumerate(new.scenes)}
    traces = run_plan(new)
    for p in patches:
        for sid in p.scene_ids:
            if sid not in index:
                raise RevisionError(f"unknown scene {sid}")
            i = index[sid]
            if p.kind == "speed":
                cur = new.scenes[i].speed
                target = p.speed if p.speed is not None else cur + (p.speed_delta or 0)
                new.scenes[i] = new.scenes[i].model_copy(update={"speed": round(min(1.5, max(0.5, target)), 2)})
            else:
                rewritten = None
                if client is not None:
                    try:
                        rewritten = _llm_rewrite(new, sid, p.level, client, traces)
                    except Exception:  # noqa: BLE001
                        rewritten = None
                try:
                    new.scenes[i] = rewritten or rewrite_scene(new, sid, p.level, traces)
                except ValueError as e:
                    raise RevisionError(str(e)) from e
        if p.kind == "rewrite" and set(p.scene_ids) == set(index):
            new = new.model_copy(update={"level": p.level})
    errs = verify_plan(new)
    if errs:
        raise RevisionError("The revision failed verification and was not applied:\n" + "\n".join(errs))
    return new


def revise(plan: LessonPlan, instruction: str, client=None) -> tuple[LessonPlan, list[Patch]]:
    patches = interpret(instruction, plan, client)
    return apply_patches(plan, patches, client), patches
