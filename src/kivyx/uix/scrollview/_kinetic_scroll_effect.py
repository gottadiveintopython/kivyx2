__all__ = ("unbounded", "instant_clamp", "spring_back", )
import math
from functools import partial


def _advance_frictional_motion(math_exp, friction, velocity, pos, dt):
    '''
    Unlike the computation used in :mod:`kivy.effects`, this implementation is frame-rate independent.
    This property is necessary for :meth:`KXScrollView.scroll_by_distance` to work accurately.
    '''
    decay = math_exp(-friction * dt)
    distance = velocity * (1 - decay) / friction
    return velocity * decay, pos + distance


def unbounded(
    math_exp, _advance_frictional_motion,
    friction, min_velocity,
    velocity, pos, min, max, dt,
):
    '''
    境界値min,maxを無視する。

    :return: tuple of (still_moving: bool, new_velocity, new_pos)
    '''
    velocity, pos = _advance_frictional_motion(math_exp, friction, velocity, pos, dt)

    if -min_velocity <= velocity <= min_velocity:
        return False, 0, pos
    else:
        return True, velocity, pos


def instant_clamp(
    math_exp, _advance_frictional_motion,
    friction, min_velocity, 
    velocity, pos, min, max, dt,
):
    '''
    境界値を超えたら即座に速度が0になり、位置は境界値に補正される。

    :return: tuple of (still_moving: bool, new_velocity, new_pos)
    '''
    velocity, pos = _advance_frictional_motion(math_exp, friction, velocity, pos, dt)

    if pos < min:
        return False, 0, min
    elif pos > max:
        return False, 0, max

    if -min_velocity <= velocity <= min_velocity:
        return False, 0, pos
    else:
        return True, velocity, pos


def spring_back(
    math_exp, math_sqrt, _advance_frictional_motion,
    spring_mass, spring_stiffness, min_overscroll, friction, min_velocity,
    velocity, pos, min, max, dt,
):
    '''
    posがmaxとminの範囲内に収まらない時にバネの力で押し戻す効果を含む計算。
    現状Kivy3.0のDampedScrollEffectと全く同じ計算をする。

    :return: tuple of (still_moving: bool, new_velocity, new_pos)
    '''
    if pos < min:
        overscroll = pos - min
        abs_overscroll = -overscroll
        overscroll_sign = -1
    elif max < pos:
        overscroll = abs_overscroll = pos - max
        overscroll_sign = 1
    else:
        overscroll = abs_overscroll = 0
        overscroll_sign = 0

    if abs_overscroll <= min_overscroll and -min_velocity <= velocity <= min_velocity:
        match overscroll_sign:
            case -1:
                return False, 0, min
            case 1:
                return False, 0, max
            case 0:
                return False, 0, pos

    if abs_overscroll > min_overscroll:
        critical_damping = 2.0 * math_sqrt(spring_stiffness * spring_mass)

        # Spring force (Hooke's law: F = -kx)
        spring_force = -spring_stiffness * overscroll

        # Damping force (F = -cv)
        damping_force = -critical_damping * velocity

        # Total acceleration (F = ma, so a = F/m)
        acceleration = (spring_force + damping_force) / spring_mass

        velocity += acceleration * dt
        pos += velocity * dt
    else:
        velocity, pos = _advance_frictional_motion(math_exp, friction, velocity, pos, dt)

    # Check for excessive bouncing
    if overscroll_sign == 1 and pos < max:
        return False, 0, max
    elif overscroll_sign == -1 and pos > min:
        return False, 0, min

    return True, velocity, pos


unbounded = partial(unbounded, math.exp, _advance_frictional_motion)
instant_clamp = partial(instant_clamp, math.exp, _advance_frictional_motion)
spring_back = partial(spring_back, math.exp, math.sqrt, _advance_frictional_motion)
