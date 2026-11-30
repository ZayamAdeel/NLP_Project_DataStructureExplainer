import pytest

from dsa_explainer.config import active_profile
from dsa_explainer.planner.templates import template_plan
from dsa_explainer.quiz import generate_quiz
from dsa_explainer.renderer.spec import scene_hashes
from dsa_explainer.revision import RevisionError, apply_patches, interpret, revise
from dsa_explainer.verifier import verify_plan


def setup():
    plan = template_plan("queue", "intermediate", "queue")
    return plan, generate_quiz(plan)


def test_slow_down_step_4_changes_only_that_clip():
    plan, quiz = setup()
    new, patches = revise(plan, "slow down step 4")
    assert patches[0].scene_ids == ["s4"] and new.scenes[3].speed == 0.75
    p = active_profile()
    a, b = scene_hashes(plan, quiz, p), scene_hashes(new, quiz, p)
    assert [k for k in b if a[k] != b[k]] == ["s4"]
    assert plan.scenes[3].speed == 1.0  # original plan untouched


def test_explain_for_beginner_rewrites_only_requested_scene():
    plan, quiz = setup()
    new, _ = revise(plan, "explain step 3 for a beginner")
    p = active_profile()
    a, b = scene_hashes(plan, quiz, p), scene_hashes(new, quiz, p)
    assert [k for k in b if a[k] != b[k]] == ["s3"]
    assert verify_plan(new) == []


def test_whole_lesson_rewrite_updates_level():
    plan, _ = setup()
    new, _ = revise(plan, "explain it for a beginner")
    assert new.level == "beginner" and verify_plan(new) == []


def test_step_ranges_and_bounds():
    plan, _ = setup()
    assert interpret("speed up steps 2 to 4", plan)[0].scene_ids == ["s2", "s3", "s4"]
    with pytest.raises(RevisionError):
        interpret("slow down step 99", plan)


def test_unintelligible_request():
    plan, _ = setup()
    with pytest.raises(RevisionError):
        interpret("make it purple", plan)
