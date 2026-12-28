"""Manually authored educational scene showing Java variable assignment."""

from manim import (
    UP,
    WHITE,
    YELLOW,
    Create,
    FadeIn,
    Indicate,
    RoundedRectangle,
    Scene,
    Text,
    Transform,
    Write,
)

BACKGROUND = "#10131C"
SECONDARY = "#A8B2C2"
PANEL = "#171C29"
VARIABLE_COLOR = "#4DA3FF"
VALUE_COLOR = "#FFD166"
RESULT_COLOR = "#65D69A"


class JavaVariableAssignment(Scene):
    """Show a Java variable's stored value changing from 10 to 20."""

    def construct(self) -> None:
        self.camera.background_color = BACKGROUND

        title = Text(
            "Java variable assignment",
            font="Arial",
            font_size=38,
            color=WHITE,
        ).to_edge(UP, buff=0.45)

        code = Text(
            "int score = 10;",
            font="Consolas",
            font_size=40,
            t2c={"score": VARIABLE_COLOR, "10": VALUE_COLOR},
        ).move_to([0, 1.65, 0])

        variable_heading = Text(
            "Variable name", font="Arial", font_size=24, color=SECONDARY
        ).move_to([-2.65, 0.45, 0])
        value_heading = Text(
            "Stored value", font="Arial", font_size=24, color=SECONDARY
        ).move_to([2.65, 0.45, 0])

        variable_box = RoundedRectangle(
            width=4.1,
            height=1.35,
            corner_radius=0.12,
            stroke_color=VARIABLE_COLOR,
            fill_color=PANEL,
            fill_opacity=1,
        ).move_to([-2.65, -0.55, 0])
        variable_name = Text(
            "score", font="Consolas", font_size=34, color=VARIABLE_COLOR
        ).move_to(variable_box.get_center())

        value_box = RoundedRectangle(
            width=3.5,
            height=1.35,
            corner_radius=0.12,
            stroke_color=VALUE_COLOR,
            fill_color=PANEL,
            fill_opacity=1,
        ).move_to([2.65, -0.55, 0])
        stored_value = Text("10", font="Consolas", font_size=42, color=VALUE_COLOR)
        stored_value.move_to(value_box.get_center())

        summary = Text(
            "Assignment stores the new value: score is now 20.",
            font="Arial",
            font_size=27,
            color=RESULT_COLOR,
        ).scale_to_fit_width(12.2)
        summary.move_to([0, -2.55, 0])

        self.play(Write(title), run_time=0.8)
        self.play(Write(code), run_time=0.8)
        self.play(
            FadeIn(variable_heading),
            FadeIn(value_heading),
            Create(variable_box),
            Write(variable_name),
            Create(value_box),
            Write(stored_value),
            run_time=0.9,
        )
        self.play(Indicate(stored_value, color=YELLOW), run_time=0.6)

        updated_code = Text(
            "score = 20;",
            font="Consolas",
            font_size=40,
            t2c={"score": VARIABLE_COLOR, "20": VALUE_COLOR},
        ).move_to(code)
        updated_value = Text(
            "20", font="Consolas", font_size=42, color=VALUE_COLOR
        ).move_to(stored_value)
        self.play(
            Transform(code, updated_code),
            Transform(stored_value, updated_value),
            Indicate(variable_name, color=VARIABLE_COLOR),
            run_time=1,
        )
        self.play(Write(summary), run_time=0.9)
        self.wait(1)
