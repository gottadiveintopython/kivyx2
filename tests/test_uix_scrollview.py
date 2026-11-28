from textwrap import dedent
import pytest
from kivy.lang import Builder
from kivyx.uix.scrollview import KXScrollView


def test_Window_to_parent(kivy_runner):
    # 'KXScrollView.scroll_by_distance()' method relies on 'Window.to_parent' raising an AttributeError
    w = kivy_runner.window
    with pytest.raises(AttributeError):
        w.to_parent


@pytest.mark.parametrize("anchor_x", ["left", "right"])
@pytest.mark.parametrize("anchor_y", ["bottom", "top"])
def test_zero_sized_content(kivy_runner, anchor_x, anchor_y):
    sv: KXScrollView = Builder.load_string(dedent(f"""
    KXScrollView:
        size: 100, 100
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: None, None
            size: 0, 0
    """))
    kivy_runner.advance_a_frame()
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
    sv: KXScrollView = Builder.load_string(dedent(f"""
    KXScrollView:
        size: 0, 0
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: None, None
            size: 100, 100
    """))
    kivy_runner.advance_a_frame()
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
    sv: KXScrollView = Builder.load_string(dedent(f"""
    KXScrollView:
        size: 0, 0
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: None, None
            size: 0, 0
    """))
    kivy_runner.advance_a_frame()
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
    sv: KXScrollView = Builder.load_string(dedent(f"""
    KXScrollView:
        anchor_x: f"{anchor_x}"
        anchor_y: f"{anchor_y}"
        Widget:
            size_hint: 1, 1
    """))
    sv.size = size
    kivy_runner.advance_a_frame()
    kivy_runner.advance_a_frame()
    assert sv.size == list(size)
    assert sv.content.size == list(size)
    assert sv.content_min_x == 0
    assert sv.content_min_y == 0
    assert sv.content_max_x == 0
    assert sv.content_max_y == 0
    assert sv.content_x == 0
    assert sv.content_y == 0


def test_scroll_to_content_itself(kivy_runner):
    sv: KXScrollView = Builder.load_string(dedent("""
    KXScrollView:
        Widget:
    """))
    kivy_runner.advance_a_frame()
    with pytest.raises(ValueError):
        sv.scroll_to_widget(sv.content)


def test_scroll_to_scrollview_itself(kivy_runner):
    sv: KXScrollView = Builder.load_string(dedent("""
    KXScrollView:
        Widget:
    """))
    kivy_runner.advance_a_frame()
    with pytest.raises(ValueError):
        sv.scroll_to_widget(sv)


@pytest.mark.parametrize("anchor_x", ["left", "right"])
@pytest.mark.parametrize("anchor_y", ["bottom", "top"])
def test_the_distance_between_edges(kivy_runner, anchor_x, anchor_y):
    sv: KXScrollView = Builder.load_string(dedent(f"""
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
