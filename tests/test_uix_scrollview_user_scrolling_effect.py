from functools import partial
import pytest


def test_the_farther_you_scroll_the_greater_the_resistance_gets():
    from kivyx.uix.scrollview._user_scrolling_effect import resist

    pos = 100
    diff = 20
    for _ in range(10):
        new_pos = resist(overscroll_resistance=1, dimension=100, pos=pos, min=0, max=100, distance=20)
        new_diff = new_pos - pos
        assert new_diff < diff
        assert new_diff > 0
        pos = new_pos
        diff = new_diff


def test_the_farther_you_scroll_the_greater_the_resistance_gets_ver_negative():
    from kivyx.uix.scrollview._user_scrolling_effect import resist

    pos = -100
    diff = 20
    for _ in range(10):
        new_pos = resist(overscroll_resistance=1, dimension=100, pos=pos, min=-100, max=0, distance=-20)
        new_diff = pos - new_pos
        assert new_diff < diff
        assert new_diff > 0
        pos = new_pos
        diff = new_diff


def test_if_the_total_distance_is_equal_then_the_result_should_be_same():
    from kivyx.uix.scrollview._user_scrolling_effect import resist

    init_pos = 150

    pos = init_pos
    for distance in [10, 20, 30]:  # 10 + 20 + 30 == 60
        pos = resist(overscroll_resistance=1, dimension=100, pos=pos, min=0, max=100, distance=distance)
    result1 = pos

    pos = init_pos
    for distance in [20, 20, 20]:  # 20 + 20 + 20 == 60
        pos = resist(overscroll_resistance=1, dimension=100, pos=pos, min=0, max=100, distance=distance)
    result2 = pos

    assert pytest.approx(result1) == result2
