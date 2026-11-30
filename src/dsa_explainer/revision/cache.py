from __future__ import annotations

from ..config import active_profile
from ..renderer.spec import scene_hashes
from ..schema import LessonPlan, Quiz


def changed_scenes(old: LessonPlan, new: LessonPlan, quiz: Quiz | None) -> list[str]:
    """Scene ids whose clip must be re-rendered. Everything else comes from the clip cache."""
    p = active_profile()
    a, b = scene_hashes(old, quiz, p), scene_hashes(new, quiz, p)
    return [sid for sid, h in b.items() if a.get(sid) != h]
