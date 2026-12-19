__all__ = ("unbounded", "instant_clamp", "resist")
import math
from functools import partial

def _clamp(value, min, max):
    return max if value >= max else (min if value <= min else value)


def unbounded(dimension, pos, min, max, distance):
    return pos + distance


def instant_clamp(dimension, pos, min, max, distance):
    return _clamp(pos + distance, min, max)


def resist(math_log1p, math_expm1, resistance_coeff, dimension, pos, min, max, distance):
    if not distance:
        return pos  # This is an accurate result
    if dimension <= 0:
        return pos  # while this is not.

    goal_pos = pos + distance
    if goal_pos < min:
        goal_sign = -1
    elif goal_pos > max:
        goal_sign = 1
    else:
        return goal_pos

    if pos < min:
        start_sign = -1
    elif pos > max:
        start_sign = 1
    else:
        start_sign = 0


    if start_sign == goal_sign:
        if distance > 0:
            distance_sign = 1
            abs_distance = distance
        else:
            distance_sign = -1
            abs_distance = -distance
        if start_sign != distance_sign:
            return goal_pos
    else:
        if goal_sign == -1:
            abs_distance = min - goal_pos
            distance_sign = -1
            pos = min
        elif goal_sign == 1:
            abs_distance = goal_pos - max
            distance_sign = 1
            pos = max
        else:
            assert False, "There is a bug in this function"

    if pos < min:
        abs_overscroll = min - pos
    elif pos > max:
        abs_overscroll = pos - max
    else:
        abs_overscroll = 0
    x = math_expm1(resistance_coeff * abs_overscroll / dimension) / resistance_coeff + abs_distance / dimension
    abs_goal_overscroll = math_log1p(resistance_coeff * x) / resistance_coeff * dimension
    if distance_sign == 1:
        return max + abs_goal_overscroll
    else:
        return min - abs_goal_overscroll


resist = partial(resist, math.log1p, math.expm1)
