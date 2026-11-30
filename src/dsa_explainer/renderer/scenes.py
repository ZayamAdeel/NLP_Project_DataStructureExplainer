"""Manim scene that draws ONE clip from a spec JSON (path in env SCENE_SPEC).

Standalone on purpose: Manim loads this file by path, so it must not import the package.
Cairo renderer, Text() only (no LaTeX). The LLM never touches this file: it only draws the
true before/after states and events that the reference data structures produced.
"""
import json
import os
import textwrap
from math import cos, sin

from manim import (DOWN, LEFT, PI, RIGHT, UP, UL, Arrow, Circle, Create, FadeIn, FadeTransform, Indicate,
                   LaggedStart, Line, Rectangle, Scene, SurroundingRectangle, Text, VGroup, config)

BG, PANEL, EDGE, TXT = "#0f172a", "#1e293b", "#38bdf8", "#f1f5f9"
HI, GOOD, BAD, MUTE, WARM = "#facc15", "#4ade80", "#f87171", "#94a3b8", "#fb923c"
VISITED, WAITING, BAR, BAR_DONE = "#166534", "#b45309", "#2563eb", "#15803d"


def T(s, size=24, color=TXT):
    return Text(str(s), font_size=size, color=color)


def cell(value, w=1.2, h=0.6, size=26):
    r = Rectangle(width=w, height=h, stroke_color=EDGE, stroke_width=3, fill_color=PANEL, fill_opacity=1)
    t = T(value, size)
    if t.width > w - 0.2:
        t.scale((w - 0.2) / t.width)
    t.move_to(r.get_center())
    return VGroup(r, t)


def lst(x):
    return ", ".join(str(i) for i in x) if x else "empty"


# ------------------------------------------------------------------ drawings
def draw_stack(st):
    items, h, y0 = st["items"], 0.5, -2.0
    g, parts = VGroup(Line([-1.5, y0, 0], [1.5, y0, 0], color=MUTE, stroke_width=4)), []
    for i, v in enumerate(items):
        c = cell(v, 2.4, h, 22)
        c.move_to([0, y0 + h / 2 + i * h, 0])
        parts.append(c)
        g.add(c)
    if items:
        lab = T("TOP", 22, HI).next_to(parts[-1], RIGHT, buff=1.0)
        g.add(lab, Arrow(lab.get_left(), parts[-1].get_right(), buff=0.1, color=HI, stroke_width=4))
    else:
        g.add(T("(empty stack)", 26, MUTE).move_to([0, y0 + 0.6, 0]))
    return g, parts


def draw_queue(st):
    items, w = st["items"], 1.3
    g, parts = VGroup(), []
    x0 = -(len(items) * w) / 2 + w / 2
    for i, v in enumerate(items):
        c = cell(v, w - 0.1, 0.8)
        c.move_to([x0 + i * w, 0, 0])
        parts.append(c)
        g.add(c)
    if items:
        f = T("FRONT", 20, HI).next_to(parts[0], DOWN, buff=0.3)
        b = T("BACK", 20, GOOD).next_to(parts[-1], DOWN, buff=0.3)
        if len(items) == 1:
            b.next_to(f, DOWN, buff=0.1)
        g.add(f, b)
    else:
        g.add(T("(empty queue)", 26, MUTE))
    return g, parts


def draw_list(st):
    items, step = st["items"], 1.9
    if not items:
        return VGroup(T("HEAD -> NULL", 30, MUTE)), []
    g, parts = VGroup(), []
    x0 = -((len(items) - 1) * step) / 2 - 0.5
    for i, v in enumerate(items):
        c = cell(v, 1.2, 0.8)
        c.move_to([x0 + i * step, 0, 0])
        parts.append(c)
        g.add(c)
        if i < len(items) - 1:
            g.add(Arrow(c.get_right(), [x0 + (i + 1) * step - 0.6, 0, 0], buff=0.05, color=MUTE, stroke_width=4))
    null = T("NULL", 22, MUTE).next_to(parts[-1], RIGHT, buff=0.8)
    g.add(Arrow(parts[-1].get_right(), null.get_left(), buff=0.05, color=MUTE, stroke_width=4), null)
    head = T("HEAD", 20, HI).next_to(parts[0], UP, buff=0.5)
    g.add(head, Arrow(head.get_bottom(), parts[0].get_top(), buff=0.05, color=HI, stroke_width=4))
    return g, parts


def draw_bst(st):
    tree = st["tree"]
    if tree is None:
        return VGroup(T("(empty tree)", 26, MUTE)), {}
    pos, counter = {}, [0]

    def layout(node, d):
        if node is None:
            return
        layout(node["l"], d + 1)
        pos[node["v"]] = (counter[0], d)
        counter[0] += 1
        layout(node["r"], d + 1)

    layout(tree, 0)
    n, maxd = counter[0], max(d for _, d in pos.values())
    sp, dy = min(1.0, 10.0 / max(n, 1)), min(0.95, 3.6 / max(maxd, 1))

    def xy(v):
        i, d = pos[v]
        return [(i - (n - 1) / 2) * sp, 2.0 - d * dy, 0]

    g, circles = VGroup(), {}

    def walk(node):
        for ch in (node["l"], node["r"]):
            if ch:
                g.add(Line(xy(node["v"]), xy(ch["v"]), color=MUTE, stroke_width=3))
                walk(ch)

    walk(tree)
    for v in pos:
        c = Circle(radius=0.3, stroke_color=EDGE, stroke_width=3, fill_color=PANEL, fill_opacity=1)
        t = T(v, 22)
        t.move_to(c.get_center())
        grp = VGroup(c, t)
        grp.move_to(xy(v))
        circles[v] = grp
        g.add(grp)
    return g, circles


def draw_graph(st):
    nodes, n = st["nodes"], len(st["nodes"])
    cx, cy, R = -2.6, 0.2, 2.0
    pos = {nd: [cx + R * cos(PI / 2 - 2 * PI * i / n), cy + R * sin(PI / 2 - 2 * PI * i / n), 0]
           for i, nd in enumerate(nodes)}
    visited, frontier = set(st["visited"]), set(st["frontier"])
    g, circles = VGroup(), {}
    for a, b in st["edges"]:
        if st["directed"]:
            g.add(Arrow(pos[a], pos[b], buff=0.32, color=MUTE, stroke_width=3))
        else:
            g.add(Line(pos[a], pos[b], color=MUTE, stroke_width=3))
    for nd in nodes:
        fill = VISITED if nd in visited else WAITING if nd in frontier else PANEL
        c = Circle(radius=0.36, stroke_color=EDGE, stroke_width=3, fill_color=fill, fill_opacity=1)
        t = T(nd, 24)
        t.move_to(c.get_center())
        grp = VGroup(c, t)
        grp.move_to(pos[nd])
        circles[nd] = grp
        g.add(grp)
    mode = st.get("mode")
    head = {"bfs": "Queue (front to back)", "dfs": "Stack (bottom to top)"}.get(mode, "Frontier")
    panel = VGroup(T(head, 22, HI), T(lst(st["frontier"]), 24), T("Visited (in order)", 22, GOOD),
                   T(lst(st["visited"]), 24)).arrange(DOWN, aligned_edge=LEFT, buff=0.22)
    panel.align_to([1.8, 0, 0], LEFT).set_y(0.3)
    g.add(panel)
    return g, circles


def draw_sort(st):
    arr, sf = st["array"], st["sorted_from"]
    mx, sp, y0 = max(max(arr), 1), 1.3, -1.9
    g, bars = VGroup(), []
    x0 = -(len(arr) - 1) * sp / 2
    for i, v in enumerate(arr):
        h = 0.4 + 2.4 * max(v, 0) / mx
        r = Rectangle(width=0.9, height=h, fill_color=BAR_DONE if i >= sf else BAR, fill_opacity=1,
                      stroke_color=EDGE, stroke_width=2)
        r.move_to([x0 + i * sp, y0 + h / 2, 0])
        grp = VGroup(r, T(v, 22).next_to(r, UP, buff=0.1))
        bars.append(grp)
        g.add(grp)
    return g, bars


DRAW = {"stack": draw_stack, "queue": draw_queue, "linked_list": draw_list, "bst": draw_bst,
        "graph": draw_graph, "sort": draw_sort}


def target(kind, parts, e):
    if kind == "bst":
        return parts.get(e.get("value"))
    if kind == "graph":
        return parts.get(e.get("node"))
    idx = e.get("index")
    return parts[idx] if idx is not None and 0 <= idx < len(parts) else None


# --------------------------------------------------------------------- scene
class ClipScene(Scene):
    def construct(self):
        with open(os.environ["SCENE_SPEC"], encoding="utf-8") as f:
            spec = json.load(f)
        self.camera.background_color = BG
        self.fps = config.frame_rate
        self.D = float(spec["duration"])
        self.t = 0.0
        if spec["kind"].startswith("quiz"):
            self.quiz_clip(spec)
        else:
            self.lesson_clip(spec)
        n = int(round((self.D - self.t) * self.fps))
        if n >= 2:
            self.wait(n / self.fps)

    # time-accounting helpers: every duration is a whole number of frames
    def snap(self, t):
        return max(2, round(t * self.fps)) / self.fps

    def run(self, *anims, rt=0.5):
        rt = self.snap(rt)
        self.play(*anims, run_time=rt)
        self.t += rt

    def caption(self, text):
        t = Text(textwrap.fill(text, 72), font_size=22, color=TXT, line_spacing=0.9)
        if t.width > 12.6:
            t.scale(12.6 / t.width)
        if t.height > 1.6:
            t.scale(1.6 / t.height)
        return t.to_edge(DOWN, buff=0.3)

    def lesson_clip(self, s):
        kind = s["structure"]
        title = T(s["title"], 38).to_edge(UP, buff=0.35)
        label = T(s["step_label"], 18, MUTE).to_corner(UL, buff=0.25)
        g0, p0 = DRAW[kind](s["before"])
        self.run(FadeIn(title), FadeIn(label), FadeIn(self.caption(s["narration"])), FadeIn(g0), rt=0.5)
        if s["kind"] != "op":
            return
        if kind == "sort":
            return self.sort_op(s, g0, p0)
        ev, changed = s["events"], s["before"] != s["after"]
        pre = [e for e in ev if e["type"] in ("visit", "remove", "peek")]
        post = [e for e in ev if e["type"] in ("add", "discover")]
        count = len(pre) + len(post) + (1 if changed else 0)
        per = max(0.25, min(0.8, (0.55 * self.D - self.t) / max(count, 1)))
        for e in pre:
            m = target(kind, p0, e)
            if m is not None:
                color = BAD if e["type"] == "remove" else GOOD if e["type"] == "peek" else HI
                self.run(Indicate(m, color=color, scale_factor=1.15), rt=per)
        g1, p1 = g0, p0
        if changed:
            g1, p1 = DRAW[kind](s["after"])
            self.run(FadeTransform(g0, g1), rt=per)
        for e in post:
            m = target(kind, p1, e)
            if m is not None:
                self.run(Indicate(m, color=GOOD if e["type"] == "add" else WARM, scale_factor=1.2), rt=per)

    def sort_op(self, s, g0, bars):
        ev = s["events"]
        unit = {"compare": 0.3, "swap": 0.4}
        scale = min(1.0, (0.6 * self.D - self.t) / max(sum(unit[e["type"]] for e in ev), 0.1))
        sp = 1.3
        for e in ev:
            i, j = e["i"], e["j"]
            rt = max(2 / self.fps, unit[e["type"]] * scale)
            if e["type"] == "compare":
                self.run(Indicate(bars[i], color=HI, scale_factor=1.1), Indicate(bars[j], color=HI, scale_factor=1.1), rt=rt)
            else:
                self.run(bars[i].animate.shift(RIGHT * sp), bars[j].animate.shift(LEFT * sp), rt=rt)
                bars[i], bars[j] = bars[j], bars[i]
        g1, _ = DRAW["sort"](s["after"])
        self.run(FadeTransform(g0, g1), rt=0.6)

    def quiz_clip(self, s):
        q = s["quiz"]
        title = T(s["title"], 34).to_edge(UP, buff=0.35)
        question = Text(textwrap.fill(q["question"], 54), font_size=30, color=TXT, line_spacing=0.9)
        if question.width > 12.4:
            question.scale(12.4 / question.width)
        question.move_to([0, 1.9, 0])
        rows = [T(f"{'ABCD'[i]}.  {o}", 28) for i, o in enumerate(q["options"])]
        opts = VGroup(*rows).arrange(DOWN, aligned_edge=LEFT, buff=0.35)
        opts.next_to(question, DOWN, buff=0.6).align_to([-4.5, 0, 0], LEFT)
        if s["kind"] == "quiz_q":
            self.run(FadeIn(title), FadeIn(question), rt=0.6)
            self.run(LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.3), rt=1.5)
            return
        self.run(FadeIn(title), FadeIn(question), FadeIn(opts), rt=0.5)
        box = SurroundingRectangle(rows[q["answer_index"]], color=GOOD, buff=0.15)
        dim = [r.animate.set_opacity(0.35) for i, r in enumerate(rows) if i != q["answer_index"]]
        self.run(Create(box), *dim, rt=0.7)
        expl = Text(textwrap.fill(q["explanation"], 80), font_size=22, color=MUTE, line_spacing=0.9)
        if expl.width > 12.4:
            expl.scale(12.4 / expl.width)
        self.run(FadeIn(expl.to_edge(DOWN, buff=0.4)), rt=0.6)
