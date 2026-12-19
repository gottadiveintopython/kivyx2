from functools import partial
import pytest


@pytest.mark.xfail(reason="Fix later", strict=True)
def test_unbounded_effect_is_framerate_independent():
    from kivyx.uix.scrollview import KXScrollView
    from kivyx.uix.scrollview._kinetic_scrolling_effect import unbounded

    p = KXScrollView.physics_params.defaultvalue.copy()
    unbounded = partial(
        unbounded,
        friction_divided_by_std_dt=p["friction"] / p["std_dt"],
        min_velocity=p["min_velocity"],
        min=None, max=None,
    )

    INIT_VELOCITY = 1000
    INIT_POS = 100

    # Simulate with constant framerate (dt=0.1)
    velocity = INIT_VELOCITY
    pos = INIT_POS
    dt = 0.1
    result1 = []
    for _ in range(4):
        still_moving, velocity, pos = unbounded(pos=pos, velocity=velocity, dt=dt)
        result1.append((velocity, pos))

    # Simulate with constant framerate (dt=0.2)
    velocity = INIT_VELOCITY
    pos = INIT_POS
    dt = 0.2
    result2 = []
    for _ in range(2):
        still_moving, velocity, pos = unbounded(pos=pos, velocity=velocity, dt=dt)
        result2.append((velocity, pos))

    assert pytest.approx(result1[1]) == result2[0]
    assert pytest.approx(result1[3]) == result2[1]
