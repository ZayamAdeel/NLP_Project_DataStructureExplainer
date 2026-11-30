from ..structures import FACT_KEYS, LIMITS, operations

SYSTEM = """You are a lesson planner for a data-structures-and-algorithms video generator.
You do NOT draw and you do NOT state data-structure states. You output a structured scene plan:
a structure type, its initial contents, and a list of scenes. A renderer draws the plan and a
verifier runs the real data structure to check every operation and every claim you make.

Rules:
- The first scene has kind "intro" (op_name empty); the last has kind "recap" (op_name empty).
  Every scene in between has kind "op" with exactly one operation from the allowed list.
- Only use the allowed operations, with correct argument counts. Never perform an illegal operation
  (for example pop on an empty stack, or step after a search has finished).
- Every "op" scene needs 1-3 claims about the state AFTER that operation, using only the allowed
  claim keys. Claim values are strings: numbers as digits ("3"), lists as JSON ('["A","B"]'),
  booleans as "true"/"false", and "null" when a value does not exist.
- Narration is spoken aloud, 15-35 words per scene, plain sentences, no markdown, no emojis, no code.
  Mention only values that really occur in that step. Write digits only for values and sizes
  that are in the state; do not invent other numbers, and do not say "step 3". Spell out symbols.
- Match the learner's level: beginner = analogies, no jargon; intermediate = precise terms;
  advanced = complexity and implementation notes.
- Plan 8 to 14 scenes. Include enough operations to show the idea, including at least one
  edge case that is legal (e.g. peek, search for a missing value).
"""


def structure_card(kind: str) -> str:
    ops = ", ".join(f"{n}/{a} args" for n, a in operations(kind).items())
    extra = {
        "graph": ' Use initial.nodes (labels) and initial.edges as "A-B" strings; start with start_bfs or '
                 "start_dfs, then call step repeatedly (one node visited per step).",
        "sort": " Put the integers to sort in initial.items (5-7 values). Each bubble_pass is one full pass.",
        "bst": " Values are distinct integers. initial.items may be empty.",
    }.get(kind, " initial.items may be empty.")
    return (f"structure '{kind}': operations = [{ops}]; claim keys = {FACT_KEYS[kind]}; "
            f"max {LIMITS[kind]} elements.{extra}")


def planner_prompt(topic: str, level: str, feedback: list[str] | None = None) -> str:
    kinds = "\n".join("- " + structure_card(k) for k in ("stack", "queue", "linked_list", "bst", "graph", "sort"))
    p = (f"Topic requested by the learner: {topic!r}\nLearner level: {level}\n\n"
         f"Choose the structure that fits the topic. Available structures:\n{kinds}\n")
    if feedback:
        p += "\nYour previous plan was REJECTED by the verifier. Fix every problem:\n" + "\n".join(
            f"- {e}" for e in feedback)
    return p


NARRATION_SYSTEM = """You rewrite the narration of ONE scene of a data-structure lesson.
Use only values that appear in the facts provided. 15-35 words, spoken-style sentences, no markdown.
Return the narration plus claims (key/value strings) about the state after the operation."""


def rewrite_prompt(structure: str, level: str, op_label: str, facts: dict, old: str) -> str:
    return (f"Structure: {structure}\nOperation: {op_label}\nTrue facts after the operation: {facts}\n"
            f"Allowed claim keys: {FACT_KEYS[structure]}\nTarget level: {level}\n"
            f"Current narration (rewrite it for the target level): {old}")


PATCH_SYSTEM = """Translate a learner's revision request about a lesson video into patches.
kind 'speed': set narration speed for steps (0.5 slow .. 1.5 fast, 1.0 normal).
kind 'rewrite': re-explain steps at a level: beginner, intermediate or advanced.
step_numbers are 1-based; use an empty list for every step. Use speed 1.0 for rewrite patches and
level 'beginner' for speed patches (those fields are ignored)."""
