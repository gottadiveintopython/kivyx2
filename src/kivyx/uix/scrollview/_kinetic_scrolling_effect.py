'''
摩擦による減速を考慮した物体の運動を計算する純粋関数を提供する。
引数の検査はしていないので不正な値(例えばminがmaxより大きい)を渡さないようにするのは利用者の責任。
'''
__all__ = ("unbounded", "instant_clamp", "spring_back", )
import math
from functools import partial

def unbounded(
    friction_divided_by_std_dt, min_velocity, 
    velocity, pos, min, max, dt,
):
    '''
    境界値min,maxを無視して摩擦による減速のみを考慮する。

    :return: tuple of (still_moving: bool, new_velocity, new_pos)
    '''
    total_force = velocity * friction_divided_by_std_dt * dt
    velocity -= total_force
    pos += velocity * dt

    if -min_velocity <= velocity <= min_velocity:
        return False, 0, pos
    else:
        return True, velocity, pos


def instant_clamp(
    friction_divided_by_std_dt, min_velocity,
    velocity, pos, min, max, dt,
):
    '''
    境界値を超えたら即座に速度が0になり、位置は境界値に補正される。

    :return: tuple of (still_moving: bool, new_velocity, new_pos)
    '''
    total_force = velocity * friction_divided_by_std_dt * dt
    velocity -= total_force
    pos += velocity * dt

    if pos < min:
        return False, 0, min
    elif pos > max:
        return False, 0, max

    if -min_velocity <= velocity <= min_velocity:
        return False, 0, pos
    else:
        return True, velocity, pos


def spring_back(
    math_sqrt, spring_mass, spring_stiffness, min_overscroll,
    friction_divided_by_std_dt, min_velocity,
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
    else:
        friction_force = velocity * friction_divided_by_std_dt * dt
        velocity -= friction_force
    pos += velocity * dt

    # Check for excessive bouncing
    if overscroll_sign == 1 and pos < max:
        return False, 0, max
    elif overscroll_sign == -1 and pos > min:
        return False, 0, min

    return True, velocity, pos


spring_back = partial(spring_back, math.sqrt)
