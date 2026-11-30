"""Offline lesson library. Plans here are built by running the real structures, so they
are correct by construction. Also used to rewrite one scene at a different level."""
from __future__ import annotations

from ..schema import Claim, Initial, LessonPlan, Op, Scene
from ..structures import initial_record
from ..verifier.trace import SceneTrace, run_plan, to_initial_dict
from .narrate import narrate

_G = dict(nodes=list("ABCDEF"), edges=["A-B", "A-C", "B-D", "C-E", "D-F", "E-F"])


def _ops(*pairs):
    return [Op(name=n, args=[str(a) for a in rest]) for n, *rest in pairs]


LESSONS: dict[str, dict] = {
    "stack": dict(
        title="Stack", structure="stack", initial=Initial(),
        ops=_ops(("push", 5), ("push", 8), ("push", 3), ("peek",), ("pop",), ("pop",), ("push", 9), ("is_empty",)),
        keywords=("stack", "lifo")),
    "queue": dict(
        title="Queue", structure="queue", initial=Initial(),
        ops=_ops(("enqueue", "A"), ("enqueue", "B"), ("enqueue", "C"), ("front",), ("dequeue",),
                 ("enqueue", "D"), ("dequeue",), ("is_empty",)),
        keywords=("queue", "fifo")),
    "linked_list": dict(
        title="Linked List", structure="linked_list", initial=Initial(),
        ops=_ops(("insert_tail", 10), ("insert_tail", 20), ("insert_head", 5), ("insert_tail", 30),
                 ("search", 20), ("delete", 10), ("search", 40)),
        keywords=("linked list", "linkedlist", "linked-list")),
    "bst": dict(
        title="Binary Search Tree", structure="bst", initial=Initial(),
        ops=_ops(*[("insert", v) for v in (8, 3, 10, 1, 6, 14)], ("search", 6), ("search", 7), ("inorder",)),
        keywords=("tree", "bst", "binary search")),
    "bfs": dict(
        title="Breadth First Search", structure="graph", initial=Initial(**_G),
        ops=_ops(("start_bfs", "A"), *[("step",)] * 6),
        keywords=("bfs", "breadth", "graph")),
    "dfs": dict(
        title="Depth First Search", structure="graph", initial=Initial(**_G),
        ops=_ops(("start_dfs", "A"), *[("step",)] * 6),
        keywords=("dfs", "depth")),
    "sort": dict(
        title="Bubble Sort", structure="sort", initial=Initial(items=["5", "2", "9", "1", "7"]),
        ops=_ops(*[("bubble_pass",)] * 4),
        keywords=("sort", "bubble")),
}
# Order matters: first match wins ("binary search tree" before generic "search").
_MATCH_ORDER = ["bfs", "dfs", "linked_list", "queue", "stack", "bst", "sort"]


class UnsupportedTopic(ValueError):
    pass


def match_topic(topic: str) -> str:
    t = topic.lower()
    for key in _MATCH_ORDER:
        if any(k in t for k in LESSONS[key]["keywords"]):
            return key
    raise UnsupportedTopic(
        f"No offline lesson for '{topic}'. Offline topics: {', '.join(LESSONS)}. "
        "Enable the Gemini planner for other topics."
    )


def _mode(structure: str, ops: list[Op]) -> str | None:
    names = [o.name for o in ops]
    return "bfs" if "start_bfs" in names else "dfs" if "start_dfs" in names else None


def _op_title(op: Op) -> str:
    return op.label() if op.args else f"{op.name}()"


def template_plan(topic: str, level: str, key: str | None = None) -> LessonPlan:
    key = key or match_topic(topic)
    L = LESSONS[key]
    kind, init, ops = L["structure"], L["initial"], L["ops"]
    mode = _mode(kind, ops)
    ds_init = to_initial_dict(kind, init)
    stub = LessonPlan(
        topic=topic, level=level, structure=kind, initial=init, mode=mode,
        scenes=[Scene(id="s1", kind="intro", title=L["title"], narration="placeholder text")]
        + [Scene(id=f"s{i + 2}", kind="op", title=_op_title(o), narration="placeholder text", op=o,
                 claims=[Claim(key="size", value="0")]) for i, o in enumerate(ops)]
        + [Scene(id=f"s{len(ops) + 2}", kind="recap", title="Recap", narration="placeholder text")],
    )
    traces = run_plan(stub)
    scenes = []
    for sc, tr in zip(stub.scenes, traces):
        text, claims = narrate(kind, sc.kind, sc.op.name if sc.op else None,
                               list(sc.op.args) if sc.op else [], tr.record, level, mode)
        scenes.append(sc.model_copy(update={
            "narration": text, "claims": [Claim(key=k, value=v) for k, v in claims]}))
    del ds_init
    return stub.model_copy(update={"scenes": scenes})


def rewrite_scene(plan: LessonPlan, scene_id: str, level: str, traces: list[SceneTrace] | None = None) -> Scene:
    """New narration + claims for one scene at the requested level, from the true trace."""
    traces = traces or run_plan(plan)
    sc = plan.scene(scene_id)
    tr = next(t for t in traces if t.scene_id == scene_id)
    try:
        text, claims = narrate(plan.structure, sc.kind, sc.op.name if sc.op else None,
                               list(sc.op.args) if sc.op else [], tr.record, level, plan.mode)
    except KeyError as e:
        raise ValueError(f"Cannot rewrite {scene_id}: {e}") from e
    return sc.model_copy(update={"narration": text, "claims": [Claim(key=k, value=v) for k, v in claims]})


__all__ = ["LESSONS", "UnsupportedTopic", "match_topic", "template_plan", "rewrite_scene", "initial_record"]
