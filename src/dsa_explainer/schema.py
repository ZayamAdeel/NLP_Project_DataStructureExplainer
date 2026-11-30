"""Pydantic models.

Two layers on purpose:
  * LLM* models are what Gemini is asked to produce. They have no defaults or
    constraints so they convert cleanly to a Gemini response schema.
  * LessonPlan / Scene / Quiz are the validated internal models.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

Kind = Literal["stack", "queue", "linked_list", "bst", "graph", "sort"]
Level = Literal["beginner", "intermediate", "advanced"]
SceneKind = Literal["intro", "op", "recap"]


class Op(BaseModel):
    name: str
    args: list[str] = Field(default_factory=list)

    def as_tuple(self) -> tuple[str, list[str]]:
        return self.name, list(self.args)

    def label(self) -> str:
        return f"{self.name}({', '.join(self.args)})"


class Claim(BaseModel):
    key: str
    value: str


class Initial(BaseModel):
    items: list[str] = Field(default_factory=list)
    nodes: list[str] = Field(default_factory=list)
    edges: list[str] = Field(default_factory=list)  # "A-B"
    directed: bool = False


class Scene(BaseModel):
    id: str
    kind: SceneKind
    title: str
    narration: str
    op: Op | None = None
    claims: list[Claim] = Field(default_factory=list)
    speed: float = 1.0

    @field_validator("speed")
    @classmethod
    def _speed(cls, v: float) -> float:
        if not 0.5 <= v <= 1.5:
            raise ValueError("speed must be between 0.5 and 1.5")
        return round(v, 2)

    @field_validator("narration")
    @classmethod
    def _narration(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 5:
            raise ValueError("narration is empty")
        return v


class LessonPlan(BaseModel):
    topic: str
    level: Level
    structure: Kind
    initial: Initial = Field(default_factory=Initial)
    scenes: list[Scene]
    mode: str | None = None  # "bfs" / "dfs" for graph lessons, derived from ops

    @model_validator(mode="after")
    def _check(self):
        ids = [s.id for s in self.scenes]
        if len(set(ids)) != len(ids):
            raise ValueError("scene ids must be unique")
        if not 3 <= len(self.scenes) <= 30:
            raise ValueError("a lesson needs between 3 and 30 scenes")
        return self

    def scene(self, scene_id: str) -> Scene:
        for s in self.scenes:
            if s.id == scene_id:
                return s
        raise KeyError(scene_id)

    def renumber(self) -> "LessonPlan":
        for i, s in enumerate(self.scenes, 1):
            s.id = f"s{i}"
        ops = [s.op.name for s in self.scenes if s.op]
        self.mode = "bfs" if "start_bfs" in ops else "dfs" if "start_dfs" in ops else None
        return self


# ---------------------------------------------------------------- LLM layer
class LLMClaim(BaseModel):
    key: str
    value: str


class LLMScene(BaseModel):
    kind: SceneKind
    title: str
    narration: str
    op_name: str          # "" for intro / recap scenes
    op_args: list[str]
    claims: list[LLMClaim]


class LLMInitial(BaseModel):
    items: list[str]
    nodes: list[str]
    edges: list[str]
    directed: bool


class LLMPlan(BaseModel):
    structure: Kind
    initial: LLMInitial
    scenes: list[LLMScene]

    def to_plan(self, topic: str, level: str) -> LessonPlan:
        scenes = [
            Scene(
                id=f"s{i}", kind=s.kind, title=s.title, narration=s.narration,
                op=Op(name=s.op_name, args=s.op_args) if s.op_name else None,
                claims=[Claim(key=c.key, value=c.value) for c in s.claims],
            )
            for i, s in enumerate(self.scenes, 1)
        ]
        return LessonPlan(
            topic=topic, level=level, structure=self.structure,
            initial=Initial(**self.initial.model_dump()), scenes=scenes,
        ).renumber()


class LLMNarration(BaseModel):
    narration: str
    claims: list[LLMClaim]


class LLMPatch(BaseModel):
    kind: Literal["speed", "rewrite"]
    step_numbers: list[int]   # 1-based; empty = every step
    speed: float              # used when kind == "speed"
    level: str                # used when kind == "rewrite"


class LLMPatchList(BaseModel):
    patches: list[LLMPatch]


# --------------------------------------------------------------------- quiz
class QuizRecipe(BaseModel):
    """Everything needed to recompute the answer by running the real structure."""
    structure: Kind
    initial: Initial
    setup_ops: list[Op]
    probe_ops: list[Op]
    fact: str
    index: int | None = None


class QuizItem(BaseModel):
    question: str
    options: list[str]
    answer_index: int
    explanation: str
    recipe: QuizRecipe


class Quiz(BaseModel):
    items: list[QuizItem]


class LLMQuizWords(BaseModel):
    questions: list[str]
