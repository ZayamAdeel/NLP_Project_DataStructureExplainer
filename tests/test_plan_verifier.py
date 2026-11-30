import pytest

from dsa_explainer.planner.templates import LESSONS, template_plan
from dsa_explainer.schema import Claim, Op
from dsa_explainer.verifier import verify_plan

LEVELS = ["beginner", "intermediate", "advanced"]


@pytest.mark.parametrize("key", list(LESSONS))
@pytest.mark.parametrize("level", LEVELS)
def test_template_plans_verify(key, level):
    assert verify_plan(template_plan("x", level, key)) == []


def _plan():
    return template_plan("stack", "beginner", "stack")


def test_wrong_claim_is_rejected():
    p = _plan()
    p.scenes[1].claims = [Claim(key="size", value="99")]
    assert any("claim size=99 is wrong" in e for e in verify_plan(p))


def test_illegal_operation_is_rejected():
    p = _plan()
    p.scenes[1].op = Op(name="pop", args=[])
    assert any("not legal" in e for e in verify_plan(p))


def test_narration_with_foreign_value_is_rejected():
    p = _plan()
    p.scenes[1].narration = "Push 77 onto the stack and watch it grow."
    assert any("77" in e for e in verify_plan(p))


def test_missing_claims_rejected():
    p = _plan()
    p.scenes[2].claims = []
    assert any("at least one claim" in e for e in verify_plan(p))


def test_min_length_by_construction():
    from dsa_explainer.config import MIN_TOTAL_SECONDS

    for key in LESSONS:
        words = sum(len(s.narration.split()) for s in template_plan("x", "intermediate", key).scenes)
        assert words / 2.6 > MIN_TOTAL_SECONDS  # ~2.6 words per second of speech
