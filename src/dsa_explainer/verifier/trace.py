"""Run a LessonPlan on the real data structure and return one Record per scene."""
from __future__ import annotations

from dataclasses import dataclass

from ..schema import Initial, LessonPlan
from ..structures import OpError, Record, make, normalize_initial


class PlanError(Exception):
    def __init__(self, scene_id: str, message: str):
        super().__init__(f"{scene_id}: {message}")
        self.scene_id = scene_id
        self.message = message


@dataclass
class SceneTrace:
    scene_id: str
    record: Record


def to_initial_dict(kind: str, initial: Initial) -> dict:
    try:
        return normalize_initial(kind, initial.items, initial.nodes, initial.edges, initial.directed)
    except OpError as e:
        raise PlanError("initial", str(e)) from e


def run_plan(plan: LessonPlan) -> list[SceneTrace]:
    """Intro/recap scenes get before == after == current state."""
    init = to_initial_dict(plan.structure, plan.initial)
    try:
        ds = make(plan.structure, init)
    except OpError as e:
        raise PlanError("initial", str(e)) from e
    out: list[SceneTrace] = []
    for sc in plan.scenes:
        if sc.op is None:
            s = ds.state()
            out.append(SceneTrace(sc.id, Record(s, s, None, [], ds.facts(None))))
            continue
        try:
            out.append(SceneTrace(sc.id, ds.step(sc.op.name, list(sc.op.args))))
        except OpError as e:
            raise PlanError(sc.id, f"{sc.op.label()} is not legal here: {e}") from e
    return out
