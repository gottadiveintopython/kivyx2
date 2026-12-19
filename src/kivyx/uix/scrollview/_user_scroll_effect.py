__all__ = ("unbounded", "instant_clamp", "resist")
import math
from functools import partial

def _clamp(value, min, max):
    return max if value >= max else (min if value <= min else value)


# dimension ... sv.width or sv.height
# pos ... sv.content_x(y)
# min ... sv.content_min_x(y)
# max ... sv.content_max_x(y)


def unbounded(dimension, pos, min, max, distance):
    return pos + distance


def instant_clamp(dimension, pos, min, max, distance):
    return _clamp(pos + distance, min, max)


def resist(math_log1p, math_expm1, overscroll_resistance, dimension, pos, min, max, distance):
    if not distance:
        return pos  # This is an accurate result
    if dimension <= 0:
        return pos  # while this is a fallback.

    # goal_pos is the position when no resistance is applied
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
    r = overscroll_resistance
    u = r / dimension
    x = math_expm1(u * abs_overscroll) / r + abs_distance / dimension
    abs_goal_overscroll = math_log1p(r * x) / u
    if distance_sign == 1:
        return max + abs_goal_overscroll
    else:
        return min - abs_goal_overscroll


resist = partial(resist, math.log1p, math.expm1)
