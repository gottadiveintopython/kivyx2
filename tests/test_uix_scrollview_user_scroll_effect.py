import pytest


@pytest.mark.parametrize("overscroll_resistance", [1, 2])
def test_the_farther_you_scroll_beyond_the_upper_bound_the_stronger_the_resistance_becomes(overscroll_resistance):
    from kivyx.uix.scrollview._user_scroll_effect import resist

    pos = 100
    diff = 20
    for _ in range(10):
        new_pos = resist(overscroll_resistance=overscroll_resistance, dimension=100, pos=pos, min=0, max=100, distance=20)
        new_diff = new_pos - pos
        assert new_diff < diff
        assert new_diff > 0
        pos = new_pos
        diff = new_diff


@pytest.mark.parametrize("overscroll_resistance", [1, 2])
def test_the_farther_you_scroll_beyond_the_lower_bound_the_stronger_the_resistance_becomes(overscroll_resistance):
    from kivyx.uix.scrollview._user_scroll_effect import resist

    pos = -100
    diff = 20
    for _ in range(10):
        new_pos = resist(overscroll_resistance=overscroll_resistance, dimension=100, pos=pos, min=-100, max=0, distance=-20)
        new_diff = pos - new_pos
        assert new_diff < diff
        assert new_diff > 0
        pos = new_pos
        diff = new_diff


def test_the_scroll_distance_is_the_same_as_long_as_the_total_finger_movement_is_the_same_and_the_direction_does_not_change_along_the_way():
    from kivyx.uix.scrollview._user_scroll_effect import resist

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
