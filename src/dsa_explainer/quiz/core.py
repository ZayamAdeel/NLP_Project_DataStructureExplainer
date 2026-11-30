"""Pure-python quiz logic: questions are built from recipes and answers come from replay."""
from __future__ import annotations

import random
from typing import Any, Callable

from ..structures import OpError, initial_record, norm, normalize_initial, simulate

ORD = ["first", "second", "third", "fourth", "fifth"]


def fmt(v: Any) -> str:
    if v is None:
        return "nothing"
    if isinstance(v, list):
        return "[" + ", ".join(str(x) for x in v) + "]"
    return str(v)


def replay(recipe: dict) -> Any:
    """Re-run setup + probe ops on the real structure and read the asked-for fact."""
    init = normalize_initial(recipe["structure"], **recipe["initial"])
    ops = [(o["name"], list(o["args"])) for o in recipe["setup_ops"] + recipe["probe_ops"]]
    facts = simulate(recipe["structure"], init, ops)[-1].facts if ops else \
        initial_record(recipe["structure"], init).facts
    v = facts[recipe["fact"]]
    return v if recipe.get("index") is None else v[recipe["index"]]


def _op(name, *args):
    return {"name": name, "args": [str(a) for a in args]}


class Ctx:
    def __init__(self, structure: str, initial: dict, ops: list[dict]):
        self.structure, self.initial, self.ops = structure, initial, ops
        self.facts = self._facts(ops)

    def _facts(self, ops):
        init = normalize_initial(self.structure, **self.initial)
        pairs = [(o["name"], list(o["args"])) for o in ops]
        return simulate(self.structure, init, pairs)[-1].facts if pairs else \
            initial_record(self.structure, init).facts

    def item(self, question, probe, fact, index=None, pool=(), expl="", setup=None):
        """Build one question; None if it cannot be asked legally or has too few options."""
        recipe = {"structure": self.structure, "initial": self.initial,
                  "setup_ops": self.ops if setup is None else setup, "probe_ops": probe,
                  "fact": fact, "index": index}
        try:
            correct = replay(recipe)
            pool = pool(correct) if callable(pool) else pool
        except (OpError, IndexError, KeyError):
            return None
        right = fmt(correct)
        wrong: list[str] = []
        for p in pool:
            s = fmt(p)
            if s != right and s not in wrong:
                wrong.append(s)
        wrong = wrong[:3]
        if not wrong:
            return None
        options = wrong + [right]
        random.Random(question).shuffle(options)
        return {"question": question, "options": options, "answer_index": options.index(right),
                "explanation": f"{expl} Running it on the real structure gives {right}.".strip(),
                "recipe": recipe}


def fresh(items, kind="int"):
    taken = {str(i) for i in items}
    cands = list("WXYZV") if any(not str(i).lstrip("-").isdigit() for i in items) else \
        ([5, 7, 4, 6, 2, 9, 11, 13, 12, 15, 16, 20] if kind == "bst" else [42, 17, 99, 7, 23, 64])
    return next(c for c in cands if str(c) not in taken)


def _ints_near(n, lo=0):
    return [x for x in (n - 1, n + 1, n + 2, n - 2, n) if x >= lo]


def gen_stack(c: Ctx):
    items, z = c.facts["items"], fresh(c.facts["items"])
    if not items:
        return []
    out = [c.item("What does pop() return if we call it next?", [_op("pop")], "result",
                  pool=items + [z], expl="A stack is last in, first out, so pop returns the newest item.")]
    if len(items) >= 2:
        out.append(c.item(f"We now call push({z}) and then pop() twice. What is on top of the stack?",
                          [_op("push", z), _op("pop"), _op("pop")], "top", pool=items + [z],
                          expl="The first pop removes the item we just pushed, the second removes the previous top."))
        n = len(items)
        out.append(c.item(f"How many items remain after pop(), pop() and push({z})?",
                          [_op("pop"), _op("pop"), _op("push", z)], "size", pool=_ints_near(n),
                          expl="Two pops remove two items and one push adds one."))
    return out


def gen_queue(c: Ctx):
    items, z = c.facts["items"], fresh(c.facts["items"])
    if not items:
        return []
    out = [c.item("What does dequeue() return if we call it next?", [_op("dequeue")], "result",
                  pool=items[::-1] + [z], expl="A queue is first in, first out, so dequeue returns the oldest item.")]
    if len(items) >= 2:
        out.append(c.item(f"We call enqueue({z}) and then dequeue() twice. Which item is now at the front?",
                          [_op("enqueue", z), _op("dequeue"), _op("dequeue")], "front", pool=items + [z],
                          expl="Each dequeue removes the oldest item; the new item waits at the back."))
        out.append(c.item(f"How many items remain after dequeue(), dequeue() and enqueue({z})?",
                          [_op("dequeue"), _op("dequeue"), _op("enqueue", z)], "size",
                          pool=_ints_near(len(items)), expl="Two removals and one addition."))
    return out


def gen_linked_list(c: Ctx):
    items = c.facts["items"]
    if len(items) < 2:
        return []
    z = fresh(items)
    return [
        c.item(f"After delete({items[1]}) and then insert_head({z}), what does the list contain from head to tail?",
               [_op("delete", items[1]), _op("insert_head", z)], "items",
               pool=lambda ok: [ok[1:] + ok[:1], ok[::-1], items + [z], [z] + items],
               expl="Delete unlinks that node; insert_head puts the new node first."),
        c.item(f"What does search({z}) return?", [_op("search", z)], "result", pool=[True, False],
               expl="Search walks from the head and reports whether the value was found."),
        c.item(f"What is the head of the list after delete({items[0]})?", [_op("delete", items[0])], "head",
               pool=items + [z], expl="Deleting the first node makes the next node the new head."),
    ]


def gen_bst(c: Ctx):
    items = c.facts["items"]
    if len(items) < 3:
        return []
    z = fresh(items, "bst")
    h = c.facts["height"]
    return [
        c.item(f"After insert({z}), what does an in-order traversal output?", [_op("insert", z)], "items",
               pool=lambda ok: [ok[::-1], items + [z], [z] + items, ok[1:] + ok[:1]],
               expl="In-order traversal of a binary search tree always yields sorted values."),
        c.item(f"What is the height of the tree after insert({z})? A single node has height 1.",
               [_op("insert", z)], "height", pool=[x for x in (h, h + 1, h - 1, h + 2) if x >= 1],
               expl="Height is the number of nodes on the longest path from the root to a leaf."),
        c.item(f"What does search({z}) return right now, before inserting it?", [_op("search", z)], "result",
               pool=[True, False], expl="Search follows one path and reports whether the value is there."),
    ]


def gen_graph(c: Ctx):
    visited = c.facts["visited"]
    first = c.ops[0]
    mode = "BFS" if first["name"] == "start_bfs" else "DFS"
    holder = "queue (front to back)" if mode == "BFS" else "stack (bottom to top)"
    nodes = c.initial["nodes"]
    if len(visited) < 3:
        return []
    start_only = [first]
    return [
        c.item(f"In this {mode} run, which node is visited third?", [], "visited", 2, pool=nodes,
               expl=f"{mode} order depends on how the {holder.split()[0]} orders discovered nodes."),
        c.item(f"We start {mode} at {first['args'][0]} and take exactly one step. What does the {holder} hold?",
               [_op("step")], "frontier", pool=lambda ok: [ok[::-1], [first["args"][0]] + ok, ok[:-1], ok[1:]],
               setup=start_only, expl="One step visits the start node and adds its unvisited neighbours."),
        c.item(f"In this {mode} run, which node is visited last?", [], "visited", -1, pool=nodes[::-1],
               expl="Every node is visited once; the last one visited ends the search."),
    ]


def gen_sort(c: Ctx):
    arr = c.facts["array"] if c.ops == [] else normalize_initial(c.structure, **c.initial)["items"]
    if len(arr) < 3:
        return []
    return [
        c.item("How many swaps does the first bubble sort pass make?", [_op("bubble_pass")], "result",
               pool=lambda ok: _ints_near(ok), setup=[], expl="A swap happens whenever a neighbouring pair is out of order."),
        c.item("What does the array look like after the first pass?", [_op("bubble_pass")], "array",
               pool=lambda ok: [arr, sorted(arr), ok[::-1], [ok[1], ok[0]] + ok[2:]], setup=[],
               expl="One pass carries the largest value to the end."),
        c.item("Which value is guaranteed to be in its final place after the first pass?", [_op("bubble_pass")],
               "placed", pool=arr, setup=[], expl="The largest value bubbles all the way to the right."),
    ]


GENERATORS: dict[str, Callable[[Ctx], list]] = {
    "stack": gen_stack, "queue": gen_queue, "linked_list": gen_linked_list,
    "bst": gen_bst, "graph": gen_graph, "sort": gen_sort,
}


def build_quiz_items(structure: str, initial: dict, ops: list[dict], n: int = 3) -> list[dict]:
    items = [i for i in GENERATORS[structure](Ctx(structure, initial, ops)) if i]
    return items[:n]


def check_item(item: dict) -> list[str]:
    errs = []
    opts = item["options"]
    if len(set(opts)) != len(opts):
        errs.append(f"duplicate options in '{item['question']}'")
    if not 0 <= item["answer_index"] < len(opts):
        return errs + [f"answer_index out of range in '{item['question']}'"]
    try:
        truth = fmt(replay(item["recipe"]))
    except Exception as e:  # noqa: BLE001
        return errs + [f"cannot replay '{item['question']}': {e}"]
    if norm(truth) != norm(opts[item["answer_index"]]):
        errs.append(f"'{item['question']}': marked answer is {opts[item['answer_index']]} but truth is {truth}")
    return errs
