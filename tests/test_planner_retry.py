"""The planner must feed verifier errors back to the LLM and accept only a verified plan."""
from dsa_explainer.planner.planner import plan_lesson
from dsa_explainer.schema import LLMClaim, LLMInitial, LLMPlan, LLMScene


def scene(kind, title, text, op="", args=(), claims=()):
    return LLMScene(kind=kind, title=title, narration=text, op_name=op, op_args=list(args),
                    claims=[LLMClaim(key=k, value=v) for k, v in claims])


def plan(bad_size):
    long = " ".join(["words"] * 30)
    scenes = [scene("intro", "Stack", "A stack is last in first out. " + long),
              scene("op", "push(5)", "Push 5 onto the stack. " + long, "push", ["5"],
                    [("size", bad_size), ("top", "5")]),
              scene("op", "push(8)", "Push 8 onto the stack. " + long, "push", ["8"], [("size", "2")]),
              scene("op", "pop()", "Pop returns 8 now. " + long, "pop", [], [("result", "8")]),
              scene("recap", "Recap", "Recap: the stack holds 1 item with 5 on top. " + long,
                    claims=[("size", "1")])]
    return LLMPlan(structure="stack", initial=LLMInitial(items=[], nodes=[], edges=[], directed=False),
                   scenes=scenes)


class FakeLLM:
    def __init__(self):
        self.calls, self.prompts = 0, []

    def generate(self, system, prompt, schema):
        self.calls += 1
        self.prompts.append(prompt)
        return plan("7" if self.calls == 1 else "1")


def test_retry_with_feedback_then_accept():
    llm = FakeLLM()
    out = plan_lesson("stacks please", "beginner", client=llm, log=lambda *_: None)
    assert llm.calls == 2 and "claim size=7 is wrong" in llm.prompts[1]
    assert out.scenes[1].claims[0].value == "1"


def test_falls_back_to_offline_library():
    class Broken:
        def generate(self, *a, **k):
            return plan("7")

    out = plan_lesson("how does a stack work", "beginner", client=Broken(), max_attempts=2, log=lambda *_: None)
    assert out.scenes[0].title == "Stack"  # template plan
