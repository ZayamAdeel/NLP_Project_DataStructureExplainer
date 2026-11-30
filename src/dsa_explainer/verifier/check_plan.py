"""Step verifier: the plan, the claims and the narration must all match the real trace."""
from __future__ import annotations

from ..schema import LessonPlan, Scene
from ..structures import LIMITS, FACT_KEYS, norm, parse_claim_value
from .narration import allowed_values, check_narration
from .trace import PlanError, SceneTrace, run_plan


class VerificationError(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("\n".join(errors))
        self.errors = errors


def check_scene(scene: Scene, trace: SceneTrace, kind: str) -> list[str]:
    errs: list[str] = []
    rec = trace.record
    if scene.kind == "op" and scene.op is None:
        errs.append(f"{scene.id}: an 'op' scene needs an operation")
    if scene.kind != "op" and scene.op is not None:
        errs.append(f"{scene.id}: '{scene.kind}' scenes must not have an operation")
    if scene.kind == "op" and not scene.claims:
        errs.append(f"{scene.id}: op scenes need at least one claim about the resulting state")

    for c in scene.claims:
        if c.key not in rec.facts or c.key not in FACT_KEYS[kind]:
            errs.append(f"{scene.id}: unknown claim key '{c.key}' (valid: {FACT_KEYS[kind]})")
            continue
        got, want = norm(parse_claim_value(c.value)), norm(rec.facts[c.key])
        if got != want:
            errs.append(f"{scene.id}: claim {c.key}={c.value} is wrong; the real value is {want}")

    claim_values = [parse_claim_value(c.value) for c in scene.claims]
    allowed = allowed_values(rec.before, rec.after, rec.result, rec.events, rec.facts,
                             scene.op.args if scene.op else [], claim_values)
    bad = check_narration(scene.narration, allowed)
    if bad:
        errs.append(f"{scene.id}: narration mentions {sorted(set(bad))}, which are not part of this step")

    if not 0.5 <= scene.speed <= 1.5:
        errs.append(f"{scene.id}: speed out of range")
    return errs


def verify_plan(plan: LessonPlan) -> list[str]:
    """Return a list of human-readable errors; empty means the plan is correct."""
    try:
        traces = run_plan(plan)
    except PlanError as e:
        return [str(e)]
    errs: list[str] = []
    limit = LIMITS[plan.structure]
    for sc, tr in zip(plan.scenes, traces):
        errs += check_scene(sc, tr, plan.structure)
        st = tr.record.after
        size = len(st.get("items") or st.get("array") or st.get("nodes") or [])
        if size > limit:
            errs.append(f"{sc.id}: {size} elements exceed the drawing limit of {limit}")
    if plan.scenes and plan.scenes[0].kind != "intro":
        errs.append("the first scene must be an intro")
    if plan.scenes and plan.scenes[-1].kind != "recap":
        errs.append("the last scene must be a recap")
    return errs


def assert_plan(plan: LessonPlan) -> None:
    errs = verify_plan(plan)
    if errs:
        raise VerificationError(errs)
