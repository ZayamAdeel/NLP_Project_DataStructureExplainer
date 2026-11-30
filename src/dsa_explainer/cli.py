"""Command line entry point (also what the Streamlit app calls in a subprocess)."""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path


def _doctor() -> int:
    from .config import active_profile, piper_model

    ok = True

    def line(name, good, detail=""):
        nonlocal ok
        ok &= bool(good)
        print(f"[{'ok' if good else 'FAIL'}] {name} {detail}")

    p = active_profile()
    print(f"profile: {p.name} {p.width}x{p.height}@{p.fps}")
    line("ffmpeg on PATH", shutil.which("ffmpeg"))
    try:
        import manim

        line("manim", True, manim.__version__)
    except ImportError:
        line("manim", False, "(uv add manim)")
    line("piper voice model", piper_model().exists(), str(piper_model()))
    try:
        from .voice import synthesize

        _, d = synthesize("Hello from the doctor command.")
        line("piper synthesis", d > 0.5, f"{d:.1f}s")
    except Exception as e:  # noqa: BLE001
        line("piper synthesis", False, str(e)[:200])
    from .planner.llm import get_client

    line("gemini key", get_client() is not None, "(optional: offline mode works without it)")
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="dsa-explainer")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="topic -> video")
    b.add_argument("topic")
    b.add_argument("--level", default="beginner", choices=["beginner", "intermediate", "advanced"])
    b.add_argument("--workdir", type=Path)
    b.add_argument("--offline", action="store_true", help="skip Gemini, use the built-in lesson library")

    r = sub.add_parser("revise", help="apply a revision such as 'slow down step 4'")
    r.add_argument("workdir", type=Path)
    r.add_argument("instruction")
    r.add_argument("--offline", action="store_true")

    v = sub.add_parser("verify", help="re-verify plan.json and quiz.json in a workdir")
    v.add_argument("workdir", type=Path)

    sub.add_parser("topics", help="list offline lessons")
    sub.add_parser("doctor", help="check ffmpeg / manim / piper / gemini")

    a = ap.parse_args(argv)
    if a.cmd == "doctor":
        return _doctor()
    if a.cmd == "topics":
        from .planner.templates import LESSONS

        for k, v in LESSONS.items():
            print(f"{k:12} {v['title']}")
        return 0
    if a.cmd == "verify":
        from .planner.planner import load_plan
        from .quiz import verify_quiz
        from .schema import Quiz
        from .verifier import verify_plan

        errs = verify_plan(load_plan(a.workdir / "plan.json"))
        qp = a.workdir / "quiz.json"
        if qp.exists():
            errs += verify_quiz(Quiz.model_validate_json(qp.read_text(encoding="utf-8")))
        print("OK: plan, narration and quiz match the real data structures" if not errs else "\n".join(errs))
        return 1 if errs else 0

    from .pipeline import build_from_topic, revise_workdir

    try:
        if a.cmd == "build":
            wd, rep = build_from_topic(a.topic, a.level, a.workdir, a.offline)
            print(f"WORKDIR={wd}")
        else:
            rep = revise_workdir(a.workdir, a.instruction, a.offline)
        print(f"OUTPUT={rep.output}")
        return 0
    except Exception as e:  # noqa: BLE001
        print(f"ERROR: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
