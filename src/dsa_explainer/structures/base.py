"""Shared helpers for the reference data structures.

These classes are the source of truth. Nothing the LLM says about a state is
trusted; every state shown on screen comes from running these.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any


class OpError(ValueError):
    """An operation that is illegal for the current state (e.g. pop on empty)."""


def coerce(v: Any) -> Any:
    """'5' -> 5, 'A' -> 'A'. Values from the LLM arrive as strings."""
    if isinstance(v, str):
        s = v.strip()
        if re.fullmatch(r"-?\d+", s):
            return int(s)
        return s
    return v


def claim_str(v: Any) -> str:
    """Canonical string form of a fact, used when writing claims."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return json.dumps(list(v))
    return str(v)


def norm(v: Any) -> Any:
    """Normalise so '3' and 3 compare equal and lists compare element-wise."""
    if v is None:
        return "null"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (list, tuple)):
        return [norm(x) for x in v]
    return str(v)


def parse_claim_value(s: str) -> Any:
    """Parse the string an LLM wrote for a claim value."""
    s = s.strip()
    try:
        return json.loads(s)
    except (ValueError, TypeError):
        return s


@dataclass
class Record:
    """What one operation did: state before/after, return value, animation events."""
    before: dict
    after: dict
    result: Any
    events: list[dict]
    facts: dict = field(default_factory=dict)


class Structure:
    kind = ""
    arity: dict[str, int] = {}

    def state(self) -> dict:  # pragma: no cover - abstract
        raise NotImplementedError

    def apply(self, name: str, args: list) -> tuple[Any, list[dict]]:  # pragma: no cover
        raise NotImplementedError

    def facts(self, result: Any) -> dict:  # pragma: no cover
        raise NotImplementedError

    def step(self, name: str, args: list) -> Record:
        if name not in self.arity:
            raise OpError(f"'{name}' is not an operation of {self.kind}; valid: {sorted(self.arity)}")
        if len(args) != self.arity[name]:
            raise OpError(f"{name} takes {self.arity[name]} argument(s), got {len(args)}")
        args = [coerce(a) for a in args]
        before = self.state()
        result, events = self.apply(name, args)
        after = self.state()
        return Record(before, after, result, events, self.facts(result))
