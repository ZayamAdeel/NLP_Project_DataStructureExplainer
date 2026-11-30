import pytest

from dsa_explainer.planner.templates import LESSONS, template_plan
from dsa_explainer.quiz import generate_quiz, verify_quiz


@pytest.mark.parametrize("key", list(LESSONS))
def test_quiz_answers_are_verified(key):
    quiz = generate_quiz(template_plan("x", "beginner", key))
    assert len(quiz.items) >= 2 and verify_quiz(quiz) == []


def test_tampered_answer_is_caught():
    quiz = generate_quiz(template_plan("x", "beginner", "stack"))
    it = quiz.items[0]
    it.answer_index = (it.answer_index + 1) % len(it.options)
    assert verify_quiz(quiz)
