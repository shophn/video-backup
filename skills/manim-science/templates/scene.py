"""Manim scene timed to a vieneu-tts narration. Copy next to the film, rename, fill the beats.

Run:  SEGMENTS=voice/segments.json manim -qh --fps 30 --disable_caching scene.py Film
Then: mux.sh media/videos/scene/1080p30/Film.mp4 voice/narration.wav voice/narration.srt out.mp4
"""
import json, os
import numpy as np
from manim import *

SEG = json.load(open(os.environ.get("SEGMENTS", "voice/segments.json"), encoding="utf-8"))
START = {s["i"]: s["start"] for s in SEG}          # narration paragraph i (1-based) starts at START[i] seconds
END_T = SEG[-1]["end"] + 0.35
FONT = "Inter"                                     # has every Vietnamese glyph; DejaVu Sans also works
config.background_color = "#0F172A"
NUMCFG = {"group_with_commas": False, "num_decimal_places": 0}
AXIS_NUMS = {"font_size": 26, "decimal_number_config": NUMCFG, "label_constructor": Text}  # no LaTeX needed


def vi(text, size=40, color=WHITE, weight=NORMAL):
    """Vietnamese text: always Text (Pango), never Tex."""
    return Text(text, font=FONT, font_size=size, color=color, weight=weight)


def num(s):
    """A Vietnamese decimal ("1,56") inside MathTypst: quote it, or Typst reads the comma as a separator."""
    return '"' + s + '"'


class Film(Scene):
    def until(self, t):
        """Wait until film time t: every beat starts exactly on its narration paragraph."""
        dt = t - self.renderer.time
        if dt > 1e-3:
            self.wait(dt)

    def construct(self):
        # 1. hook question
        title = vi("Câu hỏi mở đầu?", 44, weight=SEMIBOLD).to_edge(UP, buff=0.6)
        self.play(Write(title), run_time=1.2)

        # 2. the law or formula (MathTypst, Typst math syntax)
        self.until(START[2])
        law = MathTypst(r"E = m c^2", font_size=110)
        self.play(FadeOut(title), Write(law), run_time=1.4)

        # 3. a graph: Axes with Text labels; keep plotted curves inside y_range
        self.until(START[3])
        axes = Axes(x_range=[0, 10, 2], y_range=[0, 5, 1], x_length=10, y_length=4.5,
                    axis_config={"color": GREY_B, "include_tip": False},
                    x_axis_config={"numbers_to_include": range(0, 11, 2), **AXIS_NUMS},
                    y_axis_config={"numbers_to_include": range(0, 6), **AXIS_NUMS}).shift(UP * 0.25)
        curve = axes.plot(lambda x: 0.05 * x ** 2, x_range=[0, 10], stroke_width=6)
        curve.set_stroke(color=[BLUE, GREEN, YELLOW, RED]); curve.set_sheen_direction(RIGHT)  # gradient along x
        self.play(FadeOut(law), Create(axes), run_time=1.0)
        self.play(Create(curve), run_time=1.8)

        self.until(END_T)
