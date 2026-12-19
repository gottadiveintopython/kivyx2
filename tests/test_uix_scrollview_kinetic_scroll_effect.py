from functools import partial
import math
import pytest


@pytest.mark.parametrize("initial_velocity", [1000, -1000])
@pytest.mark.parametrize("initial_pos", [-100, 100])
@pytest.mark.parametrize("friction", [1, 10])
def test_frictional_motion_is_framerate_independent(initial_pos, initial_velocity, friction):
    from kivyx.uix.scrollview._kinetic_scroll_effect import _advance_frictional_motion

    advance = partial(_advance_frictional_motion, math.exp, friction)

    # Simulate with constant framerate (dt=0.1)
    velocity = initial_velocity
    pos = initial_pos
    for _ in range(4):
        velocity, pos = advance(pos=pos, velocity=velocity, dt=0.1)
    result1 = velocity, pos

    # Simulate with constant framerate (dt=0.2)
    velocity = initial_velocity
    pos = initial_pos
    for _ in range(2):
        velocity, pos = advance(pos=pos, velocity=velocity, dt=0.2)
    result2 = velocity, pos

    assert pytest.approx(result1) == result2

    # Simulate with variable framerate
    velocity = initial_velocity
    pos = initial_pos
    for dt in [0.05, 0.3, 0.05]:
        velocity, pos = advance(pos=pos, velocity=velocity, dt=dt)
    result3 = velocity, pos

    assert pytest.approx(result1) == result3
