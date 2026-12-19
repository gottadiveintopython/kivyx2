from textwrap import dedent
import pytest

from kivy.tests.common import UnitTestTouch
from kivyx.uix.scrollview import KXScrollView


def test_Window_to_parent(kivy_runner):
    # 'KXScrollView.scroll_by_distance()' method relies on 'Window.to_parent' raising an AttributeError
    w = kivy_runner.window
    with pytest.raises(AttributeError):
        w.to_parent


@pytest.mark.parametrize("anchor_x", ["left", "right"])
@pytest.mark.parametrize("anchor_y", ["bottom", "top"])
def test_zero_sized_content(kivy_runner, anchor_x, anchor_y):
    sv = kivy_runner.builder.load_string(dedent(f"""
    KXScrollView:
        size: 100, 100
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: None, None
            size: 0, 0
    """))
    kivy_runner.advance_frame()
    assert sv.size == [100, 100]
    assert sv.content.size == [0, 0]
    assert sv.content_min_x == 0
    assert sv.content_min_y == 0
    assert sv.content_max_x == 100
    assert sv.content_max_y == 100
    assert sv.content_x == 0 if anchor_x == "left" else 100
    assert sv.content_y == 0 if anchor_y == "bottom" else 100


@pytest.mark.parametrize("anchor_x", ["left", "right"])
@pytest.mark.parametrize("anchor_y", ["bottom", "top"])
def test_zero_sized_scrollview(kivy_runner, anchor_x, anchor_y):
    sv = kivy_runner.builder.load_string(dedent(f"""
    KXScrollView:
        size: 0, 0
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: None, None
            size: 100, 100
    """))
    kivy_runner.advance_frame()
    assert sv.size == [0, 0]
    assert sv.content.size == [100, 100]
    assert sv.content_min_x == -100
    assert sv.content_min_y == -100
    assert sv.content_max_x == 0
    assert sv.content_max_y == 0
    assert sv.content_x == 0 if anchor_x == "left" else -100
    assert sv.content_y == 0 if anchor_y == "bottom" else -100


@pytest.mark.parametrize("anchor_x", ["left", "right"])
@pytest.mark.parametrize("anchor_y", ["bottom", "top"])
def test_zero_sized_scrollview_and_content(kivy_runner, anchor_x, anchor_y):
    sv = kivy_runner.builder.load_string(dedent(f"""
    KXScrollView:
        size: 0, 0
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: None, None
            size: 0, 0
    """))
    kivy_runner.advance_frame()
    assert sv.size == [0, 0]
    assert sv.content.size == [0, 0]
    assert sv.content_min_x == 0
    assert sv.content_min_y == 0
    assert sv.content_max_x == 0
    assert sv.content_max_y == 0
    assert sv.content_x == 0
    assert sv.content_y == 0


@pytest.mark.parametrize("anchor_x", ["left", "right"])
@pytest.mark.parametrize("anchor_y", ["bottom", "top"])
@pytest.mark.parametrize('size', [(0, 0), (100, 0), (0, 100), (100, 100)])
def test_same_sized_scrollview_and_content(kivy_runner, size, anchor_x, anchor_y):
    sv = kivy_runner.builder.load_string(dedent(f"""
    KXScrollView:
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: 1, 1
    """))
    sv.size = size
    kivy_runner.advance_frame()
    kivy_runner.advance_frame()
    assert sv.size == list(size)
    assert sv.content.size == list(size)
    assert sv.content_min_x == 0
    assert sv.content_min_y == 0
    assert sv.content_max_x == 0
    assert sv.content_max_y == 0
    assert sv.content_x == 0
    assert sv.content_y == 0


def test_scroll_to_content_itself(kivy_runner):
    sv = kivy_runner.builder.load_string(dedent(f"""
    KXScrollView:
        Widget:
    """))
    kivy_runner.advance_frame()
    with pytest.raises(ValueError):
        sv.scroll_to_widget(sv.content)


def test_scroll_to_scrollview_itself(kivy_runner):
    sv = kivy_runner.builder.load_string(dedent("""
    KXScrollView:
        Widget:
    """))
    kivy_runner.advance_frame()
    with pytest.raises(ValueError):
        sv.scroll_to_widget(sv)


@pytest.mark.parametrize("anchor_x", ["left", "right"])
@pytest.mark.parametrize("anchor_y", ["bottom", "top"])
def test_the_distance_between_edges(kivy_runner, anchor_x, anchor_y):
    sv = kivy_runner.builder.load_string(dedent(f"""
    KXScrollView:
        size: 100, 100
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: None, None
            size: 200, 200
    """))
    kivy_runner.advance_frame()

    left_distance_before = sv.content_x
    bottom_distance_before = sv.content_y
    right_distance_before = left_distance_before + sv.content.width - sv.width
    top_distance_before = bottom_distance_before + sv.content.height - sv.height

    sv.content.size = [300, 300]
    kivy_runner.advance_frame()

    left_distance_after = sv.content_x
    bottom_distance_after = sv.content_y
    right_distance_after = left_distance_after + sv.content.width - sv.width
    top_distance_after = bottom_distance_after + sv.content.height - sv.height

    if anchor_x == "left":
        assert left_distance_after == left_distance_before
        assert right_distance_after != right_distance_before
    else:
        assert left_distance_after != left_distance_before
        assert right_distance_after == right_distance_before

    if anchor_y == "bottom":
        assert bottom_distance_after == bottom_distance_before
        assert top_distance_after != top_distance_before
    else:
        assert bottom_distance_after != bottom_distance_before
        assert top_distance_after == top_distance_before


@pytest.mark.parametrize("name, value", [
    ("friction", -1), ("friction", 0), ("friction", 0.99),
    ("min_velocity", -1), ("min_velocity", 0),
    ("min_overscroll", -1), ("min_overscroll", 0),
    ("spring_mass", -1), ("spring_mass", 0),
    ("spring_stiffness", -1), ("spring_stiffness", 0),
    ("overscroll_resistance", -1), ("overscroll_resistance", 0), ("overscroll_resistance", 0.99),
])
def test_invalid_physics_params(kivy_runner, name, value):
    sv = kivy_runner.builder.load_string(dedent("""
        KXScrollView:
            Widget:
        """))
    sv.physics_params[name] = value
    with pytest.raises(ValueError):
        kivy_runner.advance_frame()

@pytest.mark.parametrize("name", [
    "friction", "min_velocity", "min_overscroll", "spring_mass", "spring_stiffness", "overscroll_resistance",
])
def test_missing_physics_param(kivy_runner, name):
    sv = kivy_runner.builder.load_string(dedent("""
        KXScrollView:
            Widget:
        """))
    del sv.physics_params[name]
    with pytest.raises(ValueError):
        kivy_runner.advance_frame()


def test_unbounded_scroll(kivy_runner):
    approx = pytest.approx
    af = kivy_runner.advance_frame
    sv = kivy_runner.builder.load_string(dedent("""
        KXScrollView:
            overscroll_policy_x: "allow"
            overscroll_policy_y: "allow"
            Widget:
        """))
    sv.physics_params["friction"] = 3
    kivy_runner.window.add_widget(sv)
    af()

    t = UnitTestTouch(100, 100)
    t.touch_down()

    af(dt=0.1)
    t.touch_move(130, 130)
    # The touch hasn't moved far enough yet to be recognized as a scroll.
    assert not sv.is_user_scrolling
    assert sv.content_pos == [0, 0]

    af(dt=0.1)
    t.touch_move(160, 160)
    # The touch hasn't moved far enough yet to be recognized as a scroll.
    assert not sv.is_user_scrolling
    assert sv.content_pos == [0, 0]

    af(dt=0.1)
    t.touch_move(220, 220)
    # The touch has moved far enough to be recognized as a scroll.
    assert sv.is_user_scrolling
    assert sv.content_pos == approx([120, 120])

    af(dt=0.1)
    t.touch_move(250, 250)
    assert sv.is_user_scrolling
    assert sv.content_pos == approx([150, 150])

    t.touch_up()
    assert not sv.is_user_scrolling
    assert sv.content_pos == approx([150, 150])

    # ScrollView starts kinetic scrolling because the touch was released.
    # Only touch movement data from the most recent 1/6 second is used to calculate velocity.
    # (250 - 220) / 0.1 == 300
    assert sv._velocity_x == approx(300)
    assert sv._velocity_y == approx(300)

    # The kinetic scrolling should stop after velocity/friction pixels have been traveled.
    # kinetic_scroll_distance == velocity / friction == 300 / 3 == 100
    # final_pos == pos_at_release + kinetic_scroll_distance == 150 + 100 == 250
    for __ in range(10):
        af(dt=0.4)
    assert sv.content_pos == approx([250, 250], abs=0.2)
