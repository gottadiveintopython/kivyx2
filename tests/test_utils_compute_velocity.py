from pytest import approx

from kivyx.utils import compute_velocity


def test_all_records_are_fresh():
    # velocity_x == (x2 - x0) / (t2 - t0) == (4 - 1) / (0.3 - 0.1) == 3 / 0.2 == 15
    assert compute_velocity([(0.1, 1, 0), (0.2, 3, 0), (0.3, 4, 0)], time_window=1) \
        == approx((15, 0))


def test_first_record_is_stale():
    # velocity_x == (x2 - x1) / (t2 - t1) == (4 - 3) / (0.3 - 0.2) == 1 / 0.1 == 10
    assert compute_velocity([(0.1, 1, 0), (0.2, 3, 0), (0.3, 4, 0)], time_window=0.15) \
        == approx((10, 0))


def test_first_two_records_are_stale():
    assert compute_velocity([(0.1, 1, 0), (0.2, 3, 0), (0.3, 4, 0)], time_window=0.05, fallback=...) \
        is ...


def test_zero_duration():
    assert compute_velocity([(0, 1, 0), (0, 2, 0)], time_window=1, fallback=...) \
        is ...


def test_negative_duration():
    assert compute_velocity([(1, 1, 0), (0, 2, 0)], time_window=1, fallback=...) \
        is ...


def test_one_record():
    assert compute_velocity([(0, 1, 0)], time_window=1, fallback=...) \
        is ...
