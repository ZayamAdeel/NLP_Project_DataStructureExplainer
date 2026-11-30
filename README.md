# DSA Explainer

Type a topic ("how does a queue work", "show BFS") and get a narrated, animated video with a short quiz.
The LLM never draws and never states a data-structure state. It only plans; real code checks and renders.

```
topic ─► planner (Gemini, JSON schema) ─► verifier (runs real stack/queue/BST/graph/sort)
      ─► quiz (answers computed by replaying the structure)
      ─► Piper TTS (local) ─► audio length drives timing ─► Manim clip per scene ─► ffmpeg ─► MP4
```

## Setup (Windows, uv)

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex" # UV installation, skip if already installed

# In project directory run these:
uv python pin 3.11
uv sync
copy .env.example .env      # then fill GEMINI_API_KEY / GEMINI_MODEL, PIPER_MODEL, PIPER_BIN if needed
uv run python -m piper.download_voices en_US-lessac-mediu # Put `en_US-lessac-medium.onnx` (+ `.json`) in `models/`
uv run dsa-explainer doctor # checks ffmpeg, manim, piper voice + synthesis, gemini key
uv run pytest
uv run dsa-explainer build "how does a queue work" --level beginner --offline
uv run streamlit run app.py
```

If you use the standalone `piper.exe`, set
`PIPER_BIN` to its path (flags are auto-detected; override with `PIPER_FLAVOR=legacy|new`).

## Profiles
`DSA_PROFILE=dev` → 854x480 @ 15 fps. `DSA_PROFILE=final` → 1280x720 @ 24 fps. Cairo, one render at a time.
Profile is part of every clip's cache hash, so dev clips are never reused in a final export.

## Requirement map
| Module | Where |
|---|---|
| Lesson planner (validated JSON plan) | `planner/`, `schema.py` (Gemini response schema = Pydantic; retry loop feeds verifier errors back) |
| Animation renderer | `renderer/scenes.py` (Manim, draws only true states/events) |
| Step verifier | `verifier/` + `structures/` (plan ops, claims, narration values all checked against the real trace) |
| Narration + local voice | `planner/narrate.py`, `voice/piper_tts.py` (audio duration sets animation timing, frame-aligned) |
| Quiz with verified answers | `quiz/` (recipe replay; answers never come from the LLM) |
| Revision control | `revision/` (NL → patches → only changed clips re-render, via per-scene hashes) |

Min length: total duration is checked after TTS; export fails below 30 s (offline lessons run ~1–3 min).

## Revisions
`uv run dsa-explainer revise workspace/<lesson> "slow down step 4"` or "speed up steps 2 to 4",
"explain it for a beginner", "explain step 5 in more detail". Rewrites are verified; a failing revision is not applied.

## Offline lessons
stack, queue, linked list, BST, BFS, DFS, bubble sort (`dsa-explainer topics`). Gemini can plan any of these structures
with custom values/graphs.

## Layout limits
Stack 8, queue 7, linked list 6, BST 10, graph 8, sort 8 elements (enforced by the verifier so drawings always fit).
