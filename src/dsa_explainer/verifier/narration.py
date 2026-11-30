"""Pure-python narration checks (no pydantic) so they are trivially testable.

Rule: narration may only mention values that exist in that step's true state.
We flag (a) integers and (b) single capital letters (node / item labels) that are
not present in the step's before/after state, operation, result, events or facts.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

_COMPLEXITY = re.compile(r"O\([^)]*\)")
_STEP_REF = re.compile(r"\b(?:step|pass|question)\s+\d+", re.I)


def scalars(obj: Any) -> Iterable[str]:
    """Every scalar inside a nested structure, as strings; list lengths count as scalars too."""
    if isinstance(obj, dict):
        for v in obj.values():
            yield from scalars(v)
    elif isinstance(obj, (list, tuple, set)):
        yield str(len(obj))
        for v in obj:
            yield from scalars(v)
    elif isinstance(obj, bool) or obj is None:
        return
    else:
        yield str(obj)


def allowed_values(*sources: Any) -> set[str]:
    out: set[str] = set()
    for s in sources:
        out.update(scalars(s))
    return out


def mentioned_values(text: str) -> list[str]:
    """Integers and standalone capital letters mentioned in the narration."""
    t = _COMPLEXITY.sub(" ", text)
    t = _STEP_REF.sub(lambda m: re.sub(r"\d+", " ", m.group(0)), t)
    found = re.findall(r"(?<![\w.])-?\d+(?![\w])", t)
    for m in re.finditer(r"(?<![\w'])([A-Z])(?![\w'])", t):
        letter = m.group(1)
        nxt = t[m.end():].lstrip()[:1]
        if letter in ("A", "I") and nxt.islower():  # the article "A queue ..." / pronoun "I"
            continue
        found.append(letter)
    return found


def check_narration(text: str, allowed: set[str]) -> list[str]:
    """Return the offending values (empty list = narration is consistent)."""
    return [v for v in mentioned_values(text) if v not in allowed]
