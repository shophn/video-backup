"""Manim sample: Rayleigh scattering law, timed to the Vietnamese narration (voice/segments.json)."""
import json, os
import numpy as np
from manim import *

SEG = json.load(open(os.environ.get("SEGMENTS", "../voice/segments.json"), encoding="utf-8"))
START = {s["i"]: s["start"] for s in SEG}
END_T = SEG[-1]["end"] + 0.35
FONT = "Inter"
BLUE_L, RED_L = "#3B82F6", "#EF4444"
config.background_color = "#0F172A"
NUMCFG = {"group_with_commas": False, "num_decimal_places": 0}   # no LaTeX on this machine


def vi(text, size=40, color=WHITE, weight=NORMAL):
    return Text(text, font=FONT, font_size=size, color=color, weight=weight)


def num(s):  # Vietnamese decimal comma inside Typst math
    return '"' + s + '"'


class Rayleigh(Scene):
    def until(self, t):
        dt = t - self.renderer.time
        if dt > 1e-3:
            self.wait(dt)

    def construct(self):
        # 1. question + two waves
        title = vi("Vì sao ánh sáng xanh tán xạ mạnh hơn ánh sáng đỏ?", 40, weight=SEMIBOLD).to_edge(UP, buff=0.6)
        ax_w = dict(x_range=[0, 10], y_range=[-1, 1])
        blue = FunctionGraph(lambda x: 0.6 * np.sin(2 * PI * x / 1.4), x_range=[-6.2, 2.6], color=BLUE_L, stroke_width=6).shift(UP * 0.6)
        red = FunctionGraph(lambda x: 0.6 * np.sin(2 * PI * x / 2.2), x_range=[-6.2, 2.6], color=RED_L, stroke_width=6).shift(DOWN * 1.6)
        lb = vi("bước sóng ngắn", 30, BLUE_L).next_to(blue, RIGHT, buff=0.35)
        lr = vi("bước sóng dài", 30, RED_L).next_to(red, RIGHT, buff=0.35)
        self.play(Write(title), run_time=1.2)
        self.play(Create(blue), Create(red), FadeIn(lb), FadeIn(lr), run_time=1.6)

        # 2. the law
        self.until(START[2])
        law = MathTypst(r"I prop 1 / lambda^4", font_size=110)
        name = vi("Định luật Rayleigh", 36, YELLOW).next_to(law, DOWN, buff=0.5)
        self.play(FadeOut(blue, lb, red, lr), run_time=0.6)
        self.play(Write(law), FadeIn(name, shift=UP * 0.2), run_time=1.6)
        self.wait(0.8)
        self.play(Circumscribe(law, color=YELLOW, time_width=0.6), run_time=1.4)

        # 3. curve (700/lambda)^4 with the two colours
        self.until(START[3])
        corner = VGroup(law, name)
        self.play(corner.animate.scale(0.45).to_corner(UR, buff=0.4), FadeOut(title), run_time=0.8)
        axes = Axes(x_range=[400, 750, 50], y_range=[0, 6.5, 1], x_length=10, y_length=4.5,
                    axis_config={"color": GREY_B, "include_tip": False},
                    x_axis_config={"numbers_to_include": range(400, 751, 50), "font_size": 26, "decimal_number_config": NUMCFG, "label_constructor": Text},
                    y_axis_config={"numbers_to_include": range(0, 7), "font_size": 26, "decimal_number_config": NUMCFG, "label_constructor": Text}).shift(UP * 0.25 + LEFT * 0.2)
        xl = vi("bước sóng (nm)", 26, GREY_B).next_to(axes.x_axis, DOWN, buff=0.2)
        yl = vi("tán xạ (so với đỏ)", 26, GREY_B).rotate(PI / 2).next_to(axes.y_axis, LEFT, buff=0.55)
        curve = axes.plot(lambda l: (700 / l) ** 4, x_range=[439, 750], stroke_width=6)  # stay under y=6.5
        curve.set_stroke(color=[BLUE_L, "#22C55E", "#EAB308", RED_L]); curve.set_sheen_direction(RIGHT)
        self.play(Create(axes), FadeIn(xl, yl), run_time=1.2)
        self.play(Create(curve), run_time=1.8)
        pb, pr = axes.c2p(450, (700 / 450) ** 4), axes.c2p(700, 1)
        db, dr = Dot(pb, color=BLUE_L, radius=0.11), Dot(pr, color=RED_L, radius=0.11)
        tb = vi("450 nm", 28, BLUE_L).next_to(db, RIGHT, buff=0.2)
        tr = vi("700 nm", 28, RED_L).next_to(dr, UP, buff=0.25)
        self.play(FadeIn(db, scale=2), FadeIn(tb), run_time=0.6)
        self.play(FadeIn(dr, scale=2), FadeIn(tr), run_time=0.6)

        # 4. less than 2x in wavelength, almost 6x in scattering
        self.until(START[4])
        hb = DashedLine(axes.c2p(400, (700 / 450) ** 4), pb, color=BLUE_L)
        hr = DashedLine(axes.c2p(400, 1), pr, color=RED_L)
        w_note = vi("bước sóng: chỉ gấp 1,56 lần", 30).to_edge(DOWN, buff=0.3)
        self.play(Create(hb), Create(hr), FadeIn(w_note), run_time=1.2)
        self.until(START[4] + 3.6)
        brace = Brace(Line(axes.c2p(404, 1), axes.c2p(404, (700 / 450) ** 4)), direction=RIGHT, color=YELLOW)
        b_note = vi("tán xạ: gần 6 lần", 32, YELLOW, SEMIBOLD)
        b_note.move_to(axes.c2p(515, 4.6), aligned_edge=LEFT)  # empty area right of the curve
        self.play(GrowFromCenter(brace), Write(b_note), run_time=1.2)

        # 5. the arithmetic
        self.until(START[5])
        graph = VGroup(axes, xl, yl, curve, db, dr, tb, tr, hb, hr, w_note, brace, b_note)
        self.play(FadeOut(graph), FadeOut(corner), run_time=0.8)
        f1 = MathTypst(r"700 / 450 approx " + num("1,56"), font_size=96)
        f2 = MathTypst(r"(700 / 450)^4 approx " + num("5,9"), font_size=96)
        self.play(Write(f1), run_time=1.4)
        self.until(START[5] + 3.0)
        self.play(TransformMatchingShapes(f1, f2), run_time=1.2)
        tail = VGroup(*sorted(f2.family_members_with_points(), key=lambda m: m.get_center()[0])[-3:])  # glyphs "5,9"
        self.play(Indicate(tail, color=YELLOW, scale_factor=1.3), run_time=0.9)

        # 6. blue sky by day, orange sunset
        self.until(START[6])
        sky = Rectangle(width=config.frame_width + 0.2, height=config.frame_height + 0.2, stroke_width=0,
                        fill_opacity=1).set_fill(color=["#1D4ED8", "#60A5FA"])
        sky.set_sheen_direction(UP)
        ground = Rectangle(width=config.frame_width + 0.2, height=1.6, stroke_width=0, fill_color="#14532D",
                           fill_opacity=1).to_edge(DOWN, buff=0)
        sun = Circle(radius=0.6, stroke_width=0, fill_color="#FDE68A", fill_opacity=1).move_to(UP * 2.4 + LEFT * 3.5)
        day = vi("Ban ngày: ánh xanh tán xạ khắp trời", 34, WHITE, SEMIBOLD).to_edge(UP, buff=0.5)
        self.play(FadeOut(f2), FadeIn(sky), FadeIn(ground), FadeIn(sun), FadeIn(day), run_time=1.2)
        self.until(START[6] + 2.6)
        dusk = vi("Hoàng hôn: chỉ còn sắc đỏ cam", 34, WHITE, SEMIBOLD).to_edge(UP, buff=0.5)
        self.play(sun.animate(run_time=3.5, rate_func=smooth).move_to(DOWN * 1.9 + RIGHT * 3.2).set_fill("#F97316"),
                  sky.animate(run_time=3.5, rate_func=smooth).set_fill(color=["#7C2D12", "#FB923C"]),
                  Succession(FadeOut(day, run_time=0.6), FadeIn(dusk, run_time=0.6)))  # cross-fade, no glyph morph
        self.until(END_T)
