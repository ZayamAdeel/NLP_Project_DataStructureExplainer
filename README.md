# DSA Explainer

NLP Project

M. Zayam Adeel (22i-2436)
Muhammad Hanzala (22i-2431)

Type a topic ("how does a queue work", "show BFS") and get a narrated, animated video with a short quiz.
The LLM never draws and never states a data-structure state. It only plans; real code checks and renders.

```
topic ─► planner (Gemini, JSON schema) ─► verifier (runs real stack/queue/BST/graph/sort)
      ─► quiz (answers computed by replaying the structure)
      ─► Piper TTS (local) ─► audio length drives timing ─► Manim clip per scene ─► ffmpeg ─► MP4
```

## Models and APIs

| Role | Tool | Where it runs | Notes |
|---|---|---|---|
| Lesson planning, narration rewrites, quiz wording polish, revision interpretation | **Gemini API** via `google-genai` (model string from `GEMINI_MODEL` in `.env`) | Cloud (only network call in the project) | Structured output: the response schema is generated from Pydantic models. Optional; `--offline` skips it |
| Text to speech | **Piper**, voice `en_US-lessac-medium` | Local (CPU) | Required by the brief to be local. Speed changes use Piper's length scale |
| Animation | **Manim Community Edition** (Cairo renderer, `Text()` only, no LaTeX) | Local | One render per process |
| Video assembly | **FFmpeg** (mux audio, concat) | Local | |
| Validation | **Pydantic v2** | Local | Plan, quiz and patch schemas |
| UI | **Streamlit** | Local | Calls the CLI in a subprocess so the UI never freezes |

No API is used for speech, drawing, verification or quiz answers.

## What runs locally vs. in the cloud

**Cloud (optional):** Gemini only, for planning and rewording text. The learner's topic and level, plus scene text and true facts for rewrites, are sent. Nothing is sent when you use `--offline`.

**Local (everything else):** the reference data structures, the step verifier, quiz generation and answer checking, the offline lesson library, Piper TTS, Manim rendering, FFmpeg, the clip and audio caches, revision patching, and the Streamlit app. With no API key, the built-in lessons (stack, queue, linked list, BST, BFS, DFS, bubble sort) still produce complete verified videos with quizzes.

## Architecture

The LLM never draws and never states a data-structure state. It only proposes *operations*. Real reference implementations execute them, and every later stage reads from that true trace.

```mermaid
flowchart TD
    U[Learner: topic + level] --> P[Lesson planner]
    P -->|"scene plan JSON<br/>ops + narration + claims"| V
    G[(Gemini API<br/>cloud, optional)] <-->|structured output| P
    L[Offline lesson library<br/>built from real traces] -.fallback.-> P
    V{Step verifier}
    S[Reference structures<br/>stack, queue, list, BST, graph, sort] -->|true state trace| V
    V -->|errors fed back, retry| P
    V -->|verified plan| Q[Quiz generator<br/>answers by replaying structures]
    S --> Q
    V --> T[Piper TTS, local]
    Q --> T
    T -->|audio duration sets timing| R[Manim renderer<br/>one clip per scene]
    S -->|before/after states + events| R
    R --> C[(Clip cache<br/>hash per scene)]
    C --> F[FFmpeg mux + concat]
    F --> O[Final MP4 + quiz]
    RV[Revision control<br/>'slow down step 4'] -->|small validated patch| V
    RV -.only changed hash re-renders.-> C
```

**Flow in one paragraph.** The planner produces a validated JSON plan (via Gemini or the offline library). The verifier runs the plan on the real data structures and rejects wrong operations, wrong claims, or narration that mentions values not in that step; rejections go back to Gemini as feedback. The quiz generator builds questions whose answers come from replaying the real structure. Piper then speaks each scene, and the measured audio length (rounded to whole frames) sets the animation timing. Manim draws each scene as its own clip from the true before/after states, FFmpeg adds the audio, and clips are concatenated. Because each clip is cached by a hash of its own scene, a revision patches one scene and only that clip re-renders.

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

Put `en_US-lessac-medium.onnx` (+ `.json`) in `models/`. If you use the standalone `piper.exe`, set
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
