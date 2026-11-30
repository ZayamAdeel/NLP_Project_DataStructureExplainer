"""Registry + simulation entry points. Pure Python (no pydantic), so it is easy to test."""
from __future__ import annotations

from typing import Iterable

from .base import OpError, Record, claim_str, coerce, norm, parse_claim_value
from .bst import BST
from .graph import Graph
from .linked_list import LinkedList
from .queue_ds import Queue
from .sorting import BubbleSort
from .stack import Stack

KINDS = {"stack": Stack, "queue": Queue, "linked_list": LinkedList, "bst": BST,
         "graph": Graph, "sort": BubbleSort}

# Keys a narration claim may reference, per structure (documented to the LLM).
FACT_KEYS = {
    "stack": ["size", "top", "items", "is_empty", "result"],
    "queue": ["size", "front", "back", "items", "is_empty", "result"],
    "linked_list": ["size", "head", "tail", "items", "result"],
    "bst": ["size", "root", "height", "items", "result"],
    "graph": ["visited", "frontier", "result", "done"],
    "sort": ["array", "swaps", "passes", "placed", "is_sorted", "result"],
}

# Layout limits so every drawing fits on a 16:9 frame.
LIMITS = {"stack": 8, "queue": 7, "linked_list": 6, "bst": 10, "graph": 8, "sort": 8}


def operations(kind: str) -> dict[str, int]:
    return dict(KINDS[kind].arity)


def normalize_initial(kind: str, items=(), nodes=(), edges=(), directed=False) -> dict:
    items = [coerce(x) for x in items]
    nodes = [coerce(x) for x in nodes]
    pairs = []
    for e in edges:
        parts = [p for p in str(e).replace(" ", "").split("-") if p != ""]
        if len(parts) != 2:
            raise OpError(f"edge '{e}' must look like A-B")
        pairs.append((coerce(parts[0]), coerce(parts[1])))
    return {"items": items, "nodes": nodes, "edges": pairs, "directed": directed}


def make(kind: str, initial: dict):
    if kind not in KINDS:
        raise OpError(f"unknown structure '{kind}'")
    return KINDS[kind](initial)


def simulate(kind: str, initial: dict, ops: Iterable[tuple[str, list]]) -> list[Record]:
    ds = make(kind, initial)
    return [ds.step(name, list(args)) for name, args in ops]


def initial_record(kind: str, initial: dict) -> Record:
    ds = make(kind, initial)
    s = ds.state()
    return Record(s, s, None, [], ds.facts(None))


__all__ = ["KINDS", "FACT_KEYS", "LIMITS", "OpError", "Record", "make", "simulate", "initial_record",
           "normalize_initial", "operations", "claim_str", "norm", "parse_claim_value", "coerce"]
