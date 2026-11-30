"""Streamlit front end. Run:  uv run streamlit run app.py"""
import subprocess
import sys
from pathlib import Path

import streamlit as st

from dsa_explainer.config import active_profile, workspace_dir
from dsa_explainer.pipeline import slug
from dsa_explainer.planner.planner import load_plan
from dsa_explainer.schema import Quiz

st.set_page_config(page_title="DSA Explainer", page_icon="🎬", layout="wide")
st.title("🎬 Data Structure Explainer")
prof = active_profile()
st.caption(f"Render profile: **{prof.name}** ({prof.width}x{prof.height} @ {prof.fps} fps). "
           "Every step is verified by running the real data structure.")


def run_cli(args: list[str]) -> int:
    """Run the CLI in a subprocess so the UI never freezes; stream its log."""
    box, lines = st.empty(), []
    proc = subprocess.Popen([sys.executable, "-m", "dsa_explainer.cli", *args], stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, bufsize=1, encoding="utf-8")
    for ln in proc.stdout:
        lines.append(ln.rstrip())
        box.code("\n".join(lines[-14:]))
    return proc.wait()


with st.sidebar:
    st.header("New lesson")
    topic = st.text_input("Topic", "how does a queue work")
    level = st.selectbox("Learner level", ["beginner", "intermediate", "advanced"])
    offline = st.checkbox("Offline mode (no Gemini)", value=False,
                          help="Uses the built-in verified lessons: stack, queue, linked list, BST, BFS, DFS, bubble sort.")
    go = st.button("Generate video", type="primary", use_container_width=True)

if go:
    wd = workspace_dir(slug(topic))
    args = ["build", topic, "--level", level, "--workdir", str(wd)] + (["--offline"] if offline else [])
    with st.status("Planning, verifying, narrating and rendering…", expanded=True) as status:
        code = run_cli(args)
        status.update(label="Done" if code == 0 else "Failed", state="complete" if code == 0 else "error")
    if code == 0:
        st.session_state["wd"] = str(wd)

wd = Path(st.session_state["wd"]) if "wd" in st.session_state else None
if wd and (wd / "output.mp4").exists():
    plan = load_plan(wd / "plan.json")
    quiz = Quiz.model_validate_json((wd / "quiz.json").read_text(encoding="utf-8"))
    left, right = st.columns([3, 2])
    with left:
        st.video(str(wd / "output.mp4"))
        st.subheader("Revise")
        st.caption("Try: “slow down step 4”, “speed up steps 2 to 3”, “explain it for a beginner”, "
                   "“explain step 5 in more detail”. Only the affected clips are re-rendered.")
        text = st.text_input("Revision request", key="rev")
        if st.button("Apply revision") and text:
            with st.status("Revising…", expanded=True) as status:
                code = run_cli(["revise", str(wd), text] + (["--offline"] if offline else []))
                status.update(label="Done" if code == 0 else "Failed", state="complete" if code == 0 else "error")
            if code == 0:
                st.rerun()
    with right:
        st.subheader("Scene plan")
        for i, s in enumerate(plan.scenes, 1):
            with st.expander(f"Step {i}: {s.title}  ·  speed {s.speed}x"):
                st.write(s.narration)
                if s.claims:
                    st.caption("Verified claims: " + ", ".join(f"{c.key} = {c.value}" for c in s.claims))
        st.subheader("Quiz (answers verified by replaying the real structure)")
        for qi, q in enumerate(quiz.items):
            pick = st.radio(q.question, q.options, index=None, key=f"q{qi}")
            if pick is not None:
                if q.options.index(pick) == q.answer_index:
                    st.success(q.explanation)
                else:
                    st.error("Not quite. Try again!")
else:
    st.info("Pick a topic in the sidebar and press **Generate video**.")
