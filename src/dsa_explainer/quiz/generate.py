from __future__ import annotations

from ..schema import LessonPlan, LLMQuizWords, Quiz
from ..verifier.narration import mentioned_values
from .core import build_quiz_items, check_item


class QuizError(Exception):
    pass


def generate_quiz(plan: LessonPlan, n: int = 3) -> Quiz:
    ops = [{"name": s.op.name, "args": list(s.op.args)} for s in plan.scenes if s.op]
    items = build_quiz_items(plan.structure, plan.initial.model_dump(), ops, n)
    if not items:
        raise QuizError("could not build any quiz question for this lesson")
    quiz = Quiz.model_validate({"items": items})
    errs = verify_quiz(quiz)
    if errs:
        raise QuizError("; ".join(errs))
    return quiz


def verify_quiz(quiz: Quiz) -> list[str]:
    errs: list[str] = []
    for it in quiz.items:
        errs += check_item(it.model_dump())
    return errs


def polish_questions(quiz: Quiz, client) -> Quiz:
    """Optional: let the LLM reword questions. The answer is never taken from the LLM and a
    rewrite is rejected if it drops any value (digits / labels) the original mentioned."""
    try:
        words = client.generate(
            "Reword each quiz question to be clearer for a learner. Keep every number, letter and "
            "function call exactly as written. Return the same number of questions in the same order.",
            "\n".join(f"{i + 1}. {q.question}" for i, q in enumerate(quiz.items)), LLMQuizWords)
    except Exception:  # noqa: BLE001
        return quiz
    if len(words.questions) != len(quiz.items):
        return quiz
    items = []
    for it, new in zip(quiz.items, words.questions):
        keep = set(mentioned_values(it.question)) <= set(mentioned_values(new))
        items.append(it.model_copy(update={"question": new.strip()}) if keep and len(new) > 10 else it)
    return Quiz(items=items)
