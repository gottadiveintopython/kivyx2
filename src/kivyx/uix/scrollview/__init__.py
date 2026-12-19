__all__ = ("KXScrollView", "OverscrollPolicy", "PhysicsParams")

from typing import TypedDict, Literal, TypeAlias, Self
from functools import partial
from contextlib import contextmanager, ExitStack, nullcontext
from collections import deque

from kivy.lang import Builder
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.uix.widget import Widget
from kivy.properties import (
    NumericProperty, BooleanProperty, ObjectProperty, ReferenceListProperty, ColorProperty, DictProperty,
    OptionProperty,
)
import asynckivy as ak

from kivyx.utils import noop, compute_velocity
from kivyx.touch_filters import is_opos_colliding
from ._user_scroll_effect import _clamp

_nullctx = nullcontext()
VERTICAL_DIRECTIONS = ("up", "down")
POSITIVE_DIRECTIONS = ("up", "right")

OverscrollPolicy: TypeAlias = Literal["allow", "disallow", "resist", ]
'''
* "allow"
* "resist" - Behaves like :class:`~kivy.effects.dampedscroll.DampedScrollEffect`
* "disallow" - Behaves like :class:`~kivy.effects.scroll.ScrollEffect`
'''

class PhysicsParams(TypedDict):
    '''
    A subclass of :class:`~typing.TypedDict`.

    * **friction** ... The friction coefficient applied during kinetic scroll.
      Higher values result in stronger friction.
      Must be >= 1.

    * **min_velocity** ... :attr:`kivy.effects.kinetic.KineticEffect.min_velocity`.
      Must be > 0.

    * **min_overscroll** ... :attr:`kivy.effects.dampedscroll.DampedScrollEffect.min_overscroll`.
      Must be > 0.

    * **spring_mass** ... :attr:`kivy.effects.dampedscroll.DampedScrollEffect.spring_mass`.
      Must be > 0.

    * **spring_stiffness** ... :attr:`kivy.effects.dampedscroll.DampedScrollEffect.spring_stiffness`.
      Must be > 0.

    * **overscroll_resistance** ... The resistance coefficient applied during touch-driven scroll.
      Higher values result in stronger resistance.
      Must be >= 1.
    '''
    friction: float  #: :meta private:
    min_velocity: float  #: :meta private:
    min_overscroll: float  #: :meta private:
    spring_mass: float  #: :meta private:
    spring_stiffness: float  #: :meta private:
    overscroll_resistance: float  #: :meta private:

Builder.load_string('''
<KXScrollView>:
    canvas.before:
        PushMatrix:
        Translate:
            x: self.x
            y: self.y
        StencilPush
        Rectangle:
            pos: 0, 0
            size: self.size
        StencilUse:
        Translate:
            x: self.content_x
            y: self.content_y
    canvas.after:
        Translate:
            x: -self.content_x
            y: -self.content_y
        Color:
            rgba: self.hbar_color
        Rectangle:
            size: self.hbar_length, self.hbar_thickness
            pos: self.hbar_x, self.hbar_y
        Color:
            rgba: self.vbar_color
        Rectangle:
            size: self.vbar_thickness, self.vbar_length
            pos: self.vbar_x, self.vbar_y
        StencilUnUse
        Rectangle:
            pos: 0, 0
            size: self.size
        StencilPop:
        PopMatrix:
''')


class KXScrollView(Widget):
    '''
    Main differences from the official :class:`~kivy.uix.scrollview.ScrollView`:

    * When :attr:`do_scroll_x` is False, the content's X position can be controlled via ``pos_hint``.
    * When :attr:`do_scroll_y` is False, the content's Y position can be controlled via ``pos_hint``.
    * Nested instances work as expected, avoiding many of the issues present in the original.
    * The content can be scrolled even when it's smaller than the KXScrollView.
    * :attr:`anchor_x` and :attr:`anchor_y`.
    '''

    wheel_scroll_velocity = NumericProperty("800dp")
    '''
    Determines the scrolling velocity (in pixels per second) produced by a single mouse wheel action.
    '''

    physics_params: PhysicsParams = DictProperty({
        "friction": 5.0,
        "min_velocity": 0.5,
        "min_overscroll": 0.5,
        "spring_mass": 1.0,
        "spring_stiffness": 100.0,
        "overscroll_resistance": 2,
    })

    do_scroll_x = BooleanProperty(True)
    ''' :attr:`kivy.uix.scrollview.ScrollView.do_scroll_x` '''

    do_scroll_y = BooleanProperty(True)
    ''' :attr:`kivy.uix.scrollview.ScrollView.do_scroll_y` '''

    overscroll_policy_x: OverscrollPolicy = OptionProperty("resist", options=("allow", "resist", "disallow"))
    '''...'''

    overscroll_policy_y: OverscrollPolicy = OptionProperty("resist", options=("allow", "resist", "disallow"))
    '''...'''

    anchor_x: Literal["left", "right"] = OptionProperty("left", options=("left", "right"))
    '''
    This option is only meaningful when set to "right" and :attr:`do_scroll_x` is True.
    When this condition is met, KXScrollView behaves as follows:

    * The initial position of the content's right edge is aligned with the right edge of the KXScrollView.
    * It keeps the distance between its right edge and the content's right edge unchanged when their widths change.
    '''

    anchor_y: Literal["bottom", "top"] = OptionProperty("bottom", options=("bottom", "top"))
    '''
    This option is only meaningful when set to "top" and :attr:`do_scroll_y` is True.
    When this condition is met, KXScrollView behaves as follows:

    * The initial position of the content's top edge is aligned with the top edge of the KXScrollView.
    * It keeps the distance between its top edge and the content's top edge unchanged when their heights change.
    '''

    content: Widget | None = ObjectProperty(None, allownone=True)
    '''(read-only)'''

    content_x = NumericProperty()
    '''
    The X position of the content relative to the KXScrollView.

    When you set this directly, no constraints are enforced. This means:

    * The content's X position can violate its ``pos_hint`` even when it should be respected
      (i.e. when :attr:`do_scroll_x` is False).
    * The content's X position can extend beyond its boundaries even when :attr:`overscroll_policy_x` is set to "disallow".
    '''

    content_y = NumericProperty()
    '''
    The Y position of the content relative to the KXScrollView.

    When you set this directly, no constraints are enforced. This means:

    * The content's Y position can violate its ``pos_hint`` even when it should be respected
      (i.e. when :attr:`do_scroll_y` is False).
    * The content's Y position can extend beyond its boundaries even when :attr:`overscroll_policy_y` is set to "disallow".
    '''

    content_pos = ReferenceListProperty(content_x, content_y)
    '''
    A :class:`~kivy.properties.ReferenceListProperty` of (:attr:`content_x` and :attr:`content_y`) properties.
    '''

    content_min_x = NumericProperty()
    '''(read-only) The lower bound of the content's X position relative to the KXScrollView.'''

    content_min_y = NumericProperty()
    '''(read-only) The lower bound of the content's Y position relative to the KXScrollView.'''

    content_max_x = NumericProperty()
    '''(read-only) The higher bound of the content's X position relative to the KXScrollView.'''

    content_max_y = NumericProperty()
    '''(read-only) The higher bound of the content's Y position relative to the KXScrollView.'''

    hbar_enabled = BooleanProperty(False)  #: ...
    hbar_length_min = NumericProperty("10dp")  #: ...
    hbar_thickness = NumericProperty("10dp")  #: ...
    hbar_color = ColorProperty("#CCCCCC77")  #: ...

    hbar_x = NumericProperty()
    '''(read-only) The X position of the horizontal scrollbar relative to the KXScrollView.'''

    hbar_y = NumericProperty()
    '''
    The Y position of the horizontal scrollbar relative to the KXScrollView.

    By default, the horizontal scrollbar is placed at the bottom of the KXScrollView.
    To move it to the top, do the following:

    .. code-block:: yaml

        KXScrollView:
            hbar_y: self.height - self.hbar_thickness
    '''

    hbar_length = NumericProperty()
    '''(read-only)'''

    _content2hbar_ratio = NumericProperty(1.)
    '''
    Represents how many pixels the horizontal scroll bar moves in response to a 1-pixel horizontal
    movement of the ScrollView content.
    '''

    vbar_enabled = BooleanProperty(False)  #: ...
    vbar_length_min = NumericProperty("10dp")  #: ...
    vbar_thickness = NumericProperty("10dp")  #: ...
    vbar_color = ColorProperty("#CCCCCC77")  #: ...

    vbar_x = NumericProperty()
    '''
    The X position of the vertical scrollbar relative to the KXScrollView.

    By default, the vertical scrollbar is placed on the left side of the KXScrollView.
    To move it to the right, do the following:

    .. code-block:: yaml

        KXScrollView:
            vbar_x: self.width - self.vbar_thickness
    '''

    vbar_y = NumericProperty()
    '''(read-only) The Y position of the vertical scrollbar relative to the KXScrollView.'''

    vbar_length = NumericProperty()
    '''(read-only)'''

    _content2vbar_ratio = NumericProperty(1.)
    '''
    Represents how many pixels the vertical scroll bar moves in response to a 1-pixel vertical
    movement of the ScrollView content.
    '''

    is_user_scrolling = BooleanProperty(False)
    '''
    (read-only)
    Whether the KXScrollView is currently being scrolled through direct touch input.
    '''

    # Default values of instance attributes
    _deactivate = noop
    _trigger_kinetic_scroll_x = _trigger_kinetic_scroll_y = noop
    _cancel_kinetic_scroll_x = _cancel_kinetic_scroll_y = noop

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        f = self.fbind
        t = Clock.schedule_once(self._reset, -1)
        f("disabled", t)
        f("physics_params", t)
        f("children", t)
        f("do_scroll_x", t)
        f("do_scroll_y", t)
        f("overscroll_policy_x", t)
        f("overscroll_policy_y", t)
        f("anchor_x", t)
        f("anchor_y", t)
        f("hbar_enabled", t)
        f("vbar_enabled", t)

    def _reset(self, dt):
        self._deactivate()

        self._trigger_kinetic_scroll_x = self._trigger_kinetic_scroll_y = noop
        self._apply_user_scroll_distance_x = self._apply_user_scroll_distance_y = noop
        self._velocity_x = self._velocity_y = 0.
        self._content2hbar_ratio = self._content2vbar_ratio = 1.
        self.hbar_length = self.vbar_length = 0.

        match len(self.children):
            case 0:
                self.content = None
                return
            case 1:
                pass
            case _:
                raise Exception("KXScrollView can only have one child")
        if self.disabled:
            return
        physics_params = self.physics_params
        _verify_physics_params(physics_params)

        with ExitStack() as stack:
            defer = stack.callback
            ec = stack.enter_context

            prev_content = self.content
            self.content = c = self.children[0]

            anchor_right = self.do_scroll_x and self.anchor_x == "right"
            anchor_top = self.do_scroll_y and self.anchor_y == "top"
            if prev_content is not c:
                self.content_x = (self.width - c.width) if anchor_right else 0.
                self.content_y = (self.height - c.height) if anchor_top else 0.
            if anchor_right:
                ec(self._keep_distance_between_right_edges(c))
            if anchor_top:
                ec(self._keep_distance_between_top_edges(c))

            ec(self._keep_updating_content_size_from_hint(c))
            if self.do_scroll_x:
                self._apply_user_scroll_distance_x = partial(
                    _apply_user_scroll_distance_x,
                    self,
                    _get_user_scroll_effect(physics_params, self.overscroll_policy_x),
                )
                ec(self._keep_updating_bounds_x(c))
                trigger_x = Clock.schedule_interval(partial(
                    _advance_kinetic_scroll_x,
                    self,
                    _get_kinetic_scroll_effect(physics_params, self.overscroll_policy_x),
                ), 0)
                defer(trigger_x.cancel)
                self._cancel_kinetic_scroll_x = trigger_x.cancel
                self._trigger_kinetic_scroll_x = trigger_x.__call__
                if self.hbar_enabled:
                    ec(self._keep_updating_hbar_length_and_ratio(c))
                    ec(self._keep_updating_hbar_x())
            else:
                ec(self._keep_updating_content_x_from_hint(c))
            if self.do_scroll_y:
                self._apply_user_scroll_distance_y = partial(
                    _apply_user_scroll_distance_y,
                    self,
                    _get_user_scroll_effect(physics_params, self.overscroll_policy_y),
                )
                ec(self._keep_updating_bounds_y(c))
                trigger_y = Clock.schedule_interval(partial(
                    _advance_kinetic_scroll_y,
                    self,
                    _get_kinetic_scroll_effect(physics_params, self.overscroll_policy_y),
                ), 0)
                defer(trigger_y.cancel)
                self._cancel_kinetic_scroll_y = trigger_y.cancel
                self._trigger_kinetic_scroll_y = trigger_y.__call__
                if self.vbar_enabled:
                    ec(self._keep_updating_vbar_length_and_ratio(c))
                    ec(self._keep_updating_vbar_y())
            else:
                ec(self._keep_updating_content_y_from_hint(c))

            defer(ak.start(self._root_touch_handler()).cancel)
            self._deactivate = stack.pop_all().close

    def to_local(self, x, y, **k):
        cx, cy = self.content_pos
        sx, sy = self.pos
        return x - cx - sx, y - cy - sy

    def to_parent(self, x, y, **k):
        cx, cy = self.content_pos
        sx, sy = self.pos
        return x + cx + sx, y + cy + sy

    def _apply_transform(self, m, pos=None):
        cx, cy = self.content_pos
        sx, sy = self.pos
        m.translate(cx + sx, cy + sy, 0)
        return super()._apply_transform(m, (0, 0))

    def on_motion(self, etype, me):
        if me.type_id in self.motion_filter and 'pos' in me.profile:
            me.push()
            me.apply_transform_2d(self.to_local)
            ret = super().on_motion(etype, me)
            me.pop()
            return ret
        return super().on_motion(etype, me)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.opos):
            touch.push()
            touch.apply_transform_2d(self.to_local)
            super().on_touch_down(touch)
            touch.pop()
            return True

    def on_touch_move(self, touch):
        if self.collide_point(*touch.pos):
            touch.push()
            touch.apply_transform_2d(self.to_local)
            super().on_touch_move(touch)
            touch.pop()
            return True

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos):
            touch.push()
            touch.apply_transform_2d(self.to_local)
            super().on_touch_up(touch)
            touch.pop()
            return True

    def cancel_kinetic_scroll(self):
        ''' Cancels any ongoing kinetic scroll. '''
        self._cancel_kinetic_scroll_x()
        self._cancel_kinetic_scroll_y()
        self._velocity_x = self._velocity_y = 0

    def cancel_user_scroll(self):
        '''
        Cancels any ongoing touch-driven scroll.

        .. warning::
            Do not cache this method, as its actual implementation is stored in ``__dict__``
            and changes at runtime.
        '''

    def scroll_by_distance(self, x=None, y=None):
        '''
        Adjusts the kinetic scroll momentum to achieve the specified scroll distances.

        :param x: The distance to achieve along the X axis.
        :param y: The distance to achieve along the Y axis.

        This method cancels any ongoing touch-driven scroll.
        To avoid this, check :attr:`is_user_scrolling` before calling it:

        .. code::

            if not sv.is_user_scrolling:
                sv.scroll_by_distance(...)

        .. warning::
            This method does not work accurately if ``overscroll_policy_x(y)`` is set to ``"resist"``
            and overscrolling is in progress.
        '''
        self.cancel_user_scroll()
        p = self.physics_params
        if x is not None and self.do_scroll_x:
            self._velocity_x = _calc_velocity_needed_to_cover_distance(p["friction"], x)
            self._trigger_kinetic_scroll_x()
        if y is not None and self.do_scroll_y:
            self._velocity_y = _calc_velocity_needed_to_cover_distance(p["friction"], y)
            self._trigger_kinetic_scroll_y()

    def scroll_to_pos(self, x=None, y=None):
        '''
        Adjusts the kinetic scroll momentum to reach the specified scroll position.

        :param x: The x coordinate to scroll to.
        :param y: The y coordinate to scroll to.

        .. warning::
            This method inherits the caveats of :meth:`scroll_by_distance`,
            as it relies on that method internally.
        '''
        self.scroll_by_distance(
            None if x is None else (x - self.content_x),
            None if y is None else (y - self.content_y),
        )

    def scroll_to_widget(self, target: Widget):
        '''
        Adjusts the kinetic scroll momentum to bring ``target`` into view.

        :param target: A child or descendant of the :attr:`content`.

        .. warning::
            This method inherits the caveats of :meth:`scroll_by_distance`,
            as it relies on that method internally.
        '''
        content = self.content
        parent = target.parent
        cx, cy = target.center
        try:
            # NOTE: Might be better to use '!=' instead of 'is not' in case weak references are involved.
            while parent is not content:
                parent = parent.parent
                cx, cy = parent.to_parent(cx, cy)
        except AttributeError:  # The Window obejct doesn't have a 'to_parent' method.
            raise ValueError(f"{target} is not a child or descendant of the KXScrollView content.")
        w, h = self.size
        self.scroll_to_pos(w * 0.5 - cx, h * 0.5 - cy)

    def _is_colliding_with_hbar(self, x, y):
        return (self.hbar_x <= x < (self.hbar_x + self.hbar_length)) and \
            (self.hbar_y <= y < (self.hbar_y + self.hbar_thickness))

    def _is_colliding_with_vbar(self, x, y):
        return (self.vbar_x <= x < (self.vbar_x + self.vbar_thickness)) and \
            (self.vbar_y <= y < (self.vbar_y + self.vbar_length))

    async def _root_touch_handler(self):
        hbar_enabled = self.hbar_enabled and self.do_scroll_x
        vbar_enabled = self.vbar_enabled and self.do_scroll_y
        any_bar_enabled = hbar_enabled or vbar_enabled
        on_touch_down = partial(ak.event, self, "on_touch_down", filter=is_opos_colliding)
        open_nursery = ak.open_nursery

        while True:
            __, touch = await on_touch_down()
            if touch.is_mouse_scrolling:
                await self._handle_mouse_wheel(touch)
                continue
            async with open_nursery() as nursery:
                nursery.start(touch.ud["kivyx_abandon"].wait(), daemon=True, close_on_finish=True)
                if any_bar_enabled:
                    nursery.start(touch.ud["kivyx_touch_up"].wait(), daemon=True, close_on_finish=True)
                    x, y = touch.opos
                    x -= self.x
                    y -= self.y
                    if vbar_enabled and self._is_colliding_with_vbar(x, y):
                        await self._handle_potential_vbar_drag(touch)
                        continue
                    if hbar_enabled and self._is_colliding_with_hbar(x, y):
                        await self._handle_potential_hbar_drag(touch)
                        continue
                await self._handle_potential_scrolling_gesture(touch)

    async def _handle_mouse_wheel(self, touch):
        # STEP1: Check if scrolling is necessary or allowed in the specified direction.
        direction = touch.button[6:]  # len("scroll") == 6
        is_vertical = direction in VERTICAL_DIRECTIONS
        if is_vertical:
            if not self.do_scroll_y:
                return
            always_overscroll = self.overscroll_policy_y == "allow"
            if not always_overscroll:
                pos = self.content_y
                pos_min = self.content_min_y
                pos_max = self.content_max_y
        else:
            if not self.do_scroll_x:
                return
            always_overscroll = self.overscroll_policy_x == "allow"
            if not always_overscroll:
                pos = self.content_x
                pos_min = self.content_min_x
                pos_max = self.content_max_x
        is_positive = direction in POSITIVE_DIRECTIONS
        if always_overscroll:
            pass
        elif is_positive and pos_max > pos:
            pass
        elif (not is_positive) and pos_min < pos:
            pass
        else:
            return

        # STEP2: Claim the touch.
        await touch.ud["kivyx_touch_up"].wait()
        ex_access = touch.ud["kivyx_exclusive_access"]
        if ex_access.has_been_claimed:
            return
        ex_access.claim("scroll", self)

        # STEP3: Apply the mouse wheel scroll.
        r = self.wheel_scroll_velocity
        if not is_positive:
            r = -r
        if is_vertical:
            self._velocity_y += r
            self._trigger_kinetic_scroll_y()
        else:
            self._velocity_x += r
            self._trigger_kinetic_scroll_x()

    async def _handle_potential_scrolling_gesture(self, touch, ak=ak):
        ud = touch.ud
        ex_access = ud["kivyx_exclusive_access"]
        touch_up = ud["kivyx_touch_up"]
        do_scroll_x = self.do_scroll_x
        do_scroll_y = self.do_scroll_y

        movement_records = deque(maxlen=10)
        movement_records.append((touch.time_start, self.content_x, self.content_y))

        async with ak.open_nursery() as nursery:
            s = nursery.start
            s(touch_up.wait(), close_on_finish=True)
            s(ex_access.wait_for_someone_to_claim(), close_on_finish=True)
            if do_scroll_x:
                h_swipe_tracker = s(ud["kivyx_gestures"]["horizontal_swipe"].wait(), close_on_finish=True)
            if do_scroll_y:
                v_swipe_tracker = s(ud["kivyx_gestures"]["vertical_swipe"].wait(), close_on_finish=True)
        if ex_access.has_been_claimed or touch_up.is_fired:
            return

        # Check whether the swipe gesture would scroll beyond the content boundaries.
        total_dy = touch.y - touch.oy
        total_dx = touch.x - touch.ox
        overscroll_policy_y = self.overscroll_policy_y
        overscroll_policy_x = self.overscroll_policy_x
        if do_scroll_y and v_swipe_tracker.finished:
            if overscroll_policy_y != "disallow":
                pass
            elif total_dy > 0. and self.content_y < self.content_max_y:
                pass
            elif total_dy < 0. and self.content_y > self.content_min_y:
                pass
            else:
                return
        elif do_scroll_x and h_swipe_tracker.finished:
            if overscroll_policy_x != "disallow":
                pass
            elif total_dx > 0. and self.content_x < self.content_max_x:
                pass
            elif total_dx < 0. and self.content_x > self.content_min_x:
                pass
            else:
                return
        else:
            return

        ex_access.claim("scroll", self)
        self.cancel_user_scroll = ud["kivyx_abandon"].fire
        self.cancel_kinetic_scroll()

        do_clamp_y = do_scroll_y and overscroll_policy_y == "disallow"
        do_clamp_x = do_scroll_x and overscroll_policy_x == "disallow"
        with (
            self._keep_clamping_content_y() if do_clamp_y else _nullctx,
            self._keep_clamping_content_x() if do_clamp_x else _nullctx,
        ):
            apply_distance_x = self._apply_user_scroll_distance_x
            apply_distance_y = self._apply_user_scroll_distance_y
            append_record = movement_records.append

            # Apply the distance already traveled.
            if do_scroll_x:
                apply_distance_x(total_dx)
            if do_scroll_y:
                apply_distance_y(total_dy)
            append_record((touch.time_update, self.content_x, self.content_y))

            # Scroll the content along with the touch
            async with ak.move_on_when(touch_up.wait()):
                self.is_user_scrolling = True
                try:
                    with ak.event_freq(Window, "on_touch_move", filter=lambda w, t, touch=touch: t is touch) as on_touch_move:
                        while True:
                            await on_touch_move()
                            if do_scroll_x:
                                apply_distance_x(touch.dx)
                            if do_scroll_y:
                                apply_distance_y(touch.dy)
                            append_record((touch.time_update, self.content_x, self.content_y))
                finally:
                    self.is_user_scrolling = False

        vel_x, vel_y = compute_velocity(movement_records)
        if do_scroll_x:
            self._velocity_x = vel_x
            self._trigger_kinetic_scroll_x()
        if do_scroll_y:
            self._velocity_y = vel_y
            self._trigger_kinetic_scroll_y()

    async def _handle_potential_hbar_drag(self, touch):
        # 内側にあるwidget優先でtouchを捌かせたいので一旦待つ
        await touch.ud["kivyx_gestures"]["immediate"].wait()

        ex_access = touch.ud["kivyx_exclusive_access"]
        if ex_access.has_been_claimed:
            return
        ex_access.claim("scroll", self)
        self.cancel_user_scroll = touch.ud["kivyx_abandon"].fire
        self.cancel_kinetic_scroll()

        self.is_user_scrolling = True
        try:
            hbar2content_ratio = 1. / self._content2hbar_ratio
            apply_distance = self._apply_user_scroll_distance_x
            with (
                self._keep_clamping_content_x() if self.overscroll_policy_x == "disallow" else _nullctx,
                ak.event_freq(Window, "on_touch_move", filter=lambda w, t, touch=touch: t is touch) as on_touch_move,
            ):
                while True:
                    await on_touch_move()
                    apply_distance(touch.dx * hbar2content_ratio)
        finally:
            self.is_user_scrolling = False
            self._trigger_kinetic_scroll_x()

    async def _handle_potential_vbar_drag(self, touch):
        # 内側にあるwidget優先でtouchを捌かせたいので一旦待つ
        await touch.ud["kivyx_gestures"]["immediate"].wait()

        ex_access = touch.ud["kivyx_exclusive_access"]
        if ex_access.has_been_claimed:
            return
        ex_access.claim("scroll", self)
        self.cancel_user_scroll = touch.ud["kivyx_abandon"].fire
        self.cancel_kinetic_scroll()

        self.is_user_scrolling = True
        try:
            vbar2content_ratio = 1. / self._content2vbar_ratio
            apply_distance = self._apply_user_scroll_distance_y
            with (
                self._keep_clamping_content_y() if self.overscroll_policy_y == "disallow" else _nullctx,
                ak.event_freq(Window, "on_touch_move", filter=lambda w, t, touch=touch: t is touch) as on_touch_move,
            ):
                while True:
                    await on_touch_move()
                    apply_distance(touch.dy * vbar2content_ratio)
        finally:
            self.is_user_scrolling = False
            self._trigger_kinetic_scroll_y()

    def _update_bounds_x(self, *__):
        diff = self.width - self.content.width
        if diff < 0:
            self.content_min_x = diff
            self.content_max_x = 0
        else:
            self.content_min_x = 0
            self.content_max_x = diff
        if not self.is_user_scrolling:
            self._trigger_kinetic_scroll_x()

    @contextmanager
    def _keep_updating_bounds_x(self, content):
        f = self._update_bounds_x
        f()
        try:
            content.bind(width=f)
            self.bind(width=f)
            yield
        finally:
            content.unbind(width=f)
            self.unbind(width=f)

    def _update_bounds_y(self, *__):
        diff = self.height - self.content.height
        if diff < 0:
            self.content_min_y = diff
            self.content_max_y = 0
        else:
            self.content_min_y = 0
            self.content_max_y = diff
        if not self.is_user_scrolling:
            self._trigger_kinetic_scroll_y()

    @contextmanager
    def _keep_updating_bounds_y(self, content):
        f = self._update_bounds_y
        f()
        try:
            content.bind(height=f)
            self.bind(height=f)
            yield
        finally:
            content.unbind(height=f)
            self.unbind(height=f)

    def _clamp_content_x(self, dt, clamp=_clamp):
        self.content_x = clamp(self.content_x, self.content_min_x, self.content_max_x)

    @contextmanager
    def _keep_clamping_content_x(self):
        t = Clock.create_trigger(self._clamp_content_x, -1)
        try:
            self.bind(content_min_x=t, content_max_x=t)
            yield
        finally:
            t.cancel()
            self.unbind(content_min_x=t, content_max_x=t)

    def _clamp_content_y(self, dt, clamp=_clamp):
        self.content_y = clamp(self.content_y, self.content_min_y, self.content_max_y)

    @contextmanager
    def _keep_clamping_content_y(self):
        t = Clock.create_trigger(self._clamp_content_y, -1)
        try:
            self.bind(content_min_y=t, content_max_y=t)
            yield
        finally:
            t.cancel()
            self.unbind(content_min_y=t, content_max_y=t)

    def _update_content_size_from_hint(self, dt, max=max, min=min):
        c = self.content
        if (hint := c.size_hint_x) is not None:
            w = hint * self.width
            if (hint := c.size_hint_min_x) is not None:
                w = max(w, hint)
            if (hint := c.size_hint_max_x) is not None:
                w = min(w, hint)
            c.width = w
        if (hint := c.size_hint_y) is not None:
            h = hint * self.height
            if (hint := c.size_hint_min_y) is not None:
                h = max(h, hint)
            if (hint := c.size_hint_max_y) is not None:
                h = min(h, hint)
            c.height = h

    @contextmanager
    def _keep_updating_content_size_from_hint(self, content):
        t = Clock.schedule_once(self._update_content_size_from_hint, -1)
        try:
            content.bind(size_hint=t, size_hint_min=t, size_hint_max=t)
            self.bind(width=t, height=t)
            yield
        finally:
            t.cancel()
            content.unbind(size_hint=t, size_hint_min=t, size_hint_max=t)
            self.unbind(width=t, height=t)

    def _update_content_x_from_hint(self, dt):
        c = self.content
        get_hint = c.pos_hint.get
        if (hint := get_hint("x")) is not None:
            x = hint * self.width
        elif (hint := get_hint("right")) is not None:
            x = hint * self.width - c.width
        elif (hint := get_hint("center_x")) is not None:
            x = hint * self.width - c.width / 2.
        elif (hint := get_hint("center")) is not None:
            x = hint[0] * self.width - c.width / 2.
        elif (hint := get_hint("pos")) is not None:
            x = hint[0] * self.width
        else:
            return
        self.content_x = x

    @contextmanager
    def _keep_updating_content_x_from_hint(self, content):
        t = Clock.schedule_once(self._update_content_x_from_hint, -1)
        try:
            content.bind(pos_hint=t, width=t)
            self.bind(width=t)
            yield
        finally:
            t.cancel()
            content.unbind(pos_hint=t, width=t)
            self.unbind(width=t)

    def _update_content_y_from_hint(self, dt):
        c = self.content
        get_hint = c.pos_hint.get
        if (hint := get_hint("y")) is not None:
            y = hint * self.height
        elif (hint := get_hint("top")) is not None:
            y = hint * self.height - c.height
        elif (hint := get_hint("center_y")) is not None:
            y = hint * self.height - c.height / 2.
        elif (hint := get_hint("center")) is not None:
            y = hint[1] * self.height - c.height / 2.
        elif (hint := get_hint("pos")) is not None:
            y = hint[1] * self.height
        else:
            return
        self.content_y = y

    @contextmanager
    def _keep_updating_content_y_from_hint(self, content):
        t = Clock.schedule_once(self._update_content_y_from_hint, -1)
        try:
            content.bind(pos_hint=t, height=t)
            self.bind(height=t)
            yield
        finally:
            t.cancel()
            content.unbind(pos_hint=t, height=t)
            self.unbind(height=t)

    def _update_hbar_length_and_ratio(self, dt, max=max):
        self_width = self.width
        w = self.content.width

        scrollable_width = self_width - w
        if not scrollable_width:
            self.hbar_length = 0
            self._content2hbar_ratio = 1.
            return
        if scrollable_width < 0:
            hbar_length = self_width / w * self_width
        else:
            hbar_length = w
        hbar_length = max(hbar_length, self.hbar_length_min)
        self.hbar_length = hbar_length
        self._content2hbar_ratio = (self_width - hbar_length) / scrollable_width

    @contextmanager
    def _keep_updating_hbar_length_and_ratio(self, content):
        t = Clock.schedule_once(self._update_hbar_length_and_ratio, -1)
        try:
            self.bind(width=t, hbar_length_min=t)
            content.bind(width=t)
            yield
        finally:
            t.cancel()
            self.unbind(width=t, hbar_length_min=t)
            content.unbind(width=t)

    def _update_vbar_length_and_ratio(self, dt, max=max):
        self_height = self.height
        h = self.content.height

        scrollable_height = self_height - h
        if not scrollable_height:
            self.vbar_length = 0
            self._content2vbar_ratio = 1.
            return
        if scrollable_height < 0:
            vbar_length = self_height / h * self_height
        else:
            vbar_length = h
        vbar_length = max(vbar_length, self.vbar_length_min)
        self.vbar_length = vbar_length
        self._content2vbar_ratio = (self_height - vbar_length) / scrollable_height

    @contextmanager
    def _keep_updating_vbar_length_and_ratio(self, content):
        t = Clock.schedule_once(self._update_vbar_length_and_ratio, -1)
        try:
            self.bind(height=t, vbar_length_min=t)
            content.bind(height=t)
            yield
        finally:
            t.cancel()
            self.unbind(height=t, vbar_length_min=t)
            content.unbind(height=t)

    def _update_hbar_x(self, *__):
        self.hbar_x = self.content_x * self._content2hbar_ratio

    @contextmanager
    def _keep_updating_hbar_x(self):
        f = self._update_hbar_x
        try:
            self.bind(content_x=f, _content2hbar_ratio=f)
            yield
        finally:
            self.unbind(content_x=f, _content2hbar_ratio=f)

    def _update_vbar_y(self, *__):
        self.vbar_y = self.content_y * self._content2vbar_ratio

    @contextmanager
    def _keep_updating_vbar_y(self):
        f = self._update_vbar_y
        try:
            self.bind(content_y=f, _content2vbar_ratio=f)
            yield
        finally:
            self.unbind(content_y=f, _content2vbar_ratio=f)

    @staticmethod
    def _increase_content_x_by_the_amount_the_self_width_increases(self, width):
        self.content_x += width - self._prev_width
        self._prev_width = width

    def _decrease_content_x_by_the_amount_the_content_width_increases(self, content, width):
        self.content_x -= width - self._prev_content_width
        self._prev_content_width = width

    @contextmanager
    def _keep_distance_between_right_edges(self, content):
        '''
        Keeps the distance between `self.right` and `content.right` unchanged when their widths change.
        '''
        self._prev_width = self.width
        self._prev_content_width = content.width
        f1 = self._increase_content_x_by_the_amount_the_self_width_increases
        f2 = self._decrease_content_x_by_the_amount_the_content_width_increases
        try:
            self.bind(width=f1)
            content.bind(width=f2)
            yield
        finally:
            self.unbind(width=f1)
            content.unbind(width=f2)

    @staticmethod
    def _increase_content_y_by_the_amount_the_self_height_increases(self, height):
        self.content_y += height - self._prev_height
        self._prev_height = height

    def _decrease_content_y_by_the_amount_the_content_height_increases(self, content, height):
        self.content_y -= height - self._prev_content_height
        self._prev_content_height = height

    @contextmanager
    def _keep_distance_between_top_edges(self, content):
        '''
        Keeps the distance between `self.top` and `content.top` unchanged when their heights change.
        '''
        self._prev_height = self.height
        self._prev_content_height = content.height
        f1 = self._increase_content_y_by_the_amount_the_self_height_increases
        f2 = self._decrease_content_y_by_the_amount_the_content_height_increases
        try:
            self.bind(height=f1)
            content.bind(height=f2)
            yield
        finally:
            self.unbind(height=f1)
            content.unbind(height=f2)


def _advance_kinetic_scroll_x(sv: KXScrollView, effect, dt):
    still_moving, sv._velocity_x, sv.content_x = effect(
        sv._velocity_x,
        sv.content_x,
        sv.content_min_x,
        sv.content_max_x,
        dt,
    )
    return still_moving


def _advance_kinetic_scroll_y(sv: KXScrollView, effect, dt):
    still_moving, sv._velocity_y, sv.content_y = effect(
        sv._velocity_y,
        sv.content_y,
        sv.content_min_y,
        sv.content_max_y,
        dt,
    )
    return still_moving


def _apply_user_scroll_distance_x(sv: KXScrollView, effect, distance):
    sv.content_x = effect(sv.width, sv.content_x, sv.content_min_x, sv.content_max_x, distance)


def _apply_user_scroll_distance_y(sv: KXScrollView, effect, distance):
    sv.content_y = effect(sv.height, sv.content_y, sv.content_min_y, sv.content_max_y, distance)


def _calc_velocity_needed_to_cover_distance(friction, distance):
    return friction * distance


def _get_kinetic_scroll_effect(physics_params, overscroll_policy):
    from . import _kinetic_scroll_effect as mod
    p = physics_params
    match overscroll_policy:
        case "resist":
            return partial(
                mod.spring_back,
                p["spring_mass"],
                p["spring_stiffness"],
                p["min_overscroll"],
                p["friction"],
                p["min_velocity"],
            )
        case "disallow":
            return partial(
                mod.instant_clamp,
                p["friction"],
                p["min_velocity"],
            )
        case _:  # "allow"
            return partial(
                mod.unbounded,
                p["friction"],
                p["min_velocity"],
            )


def _get_user_scroll_effect(physics_params, overscroll_policy):
    from . import _user_scroll_effect as mod
    match overscroll_policy:
        case "resist":
            return partial(mod.resist, physics_params["overscroll_resistance"])
        case "disallow":
            return mod.instant_clamp
        case _:  # "allow"
            return mod.unbounded


def _verify_physics_params(physics_params):
    p = physics_params
    try:
        if p["spring_mass"] <= 0:
            raise ValueError("spring_mass must be positive")
        if p["spring_stiffness"] <= 0:
            raise ValueError("spring_stiffness must be positive")
        if p["min_overscroll"] <= 0:
            raise ValueError("min_overscroll must be positive")
        if p["friction"] < 1:
            raise ValueError("friction must be equal to or greater than 1")
        if p["min_velocity"] <= 0:
            raise ValueError("min_velocity must be positive")
        if p["overscroll_resistance"] < 1:
            raise ValueError("overscroll_resistance must be equal to or greater than 1")
    except KeyError as e:
        raise ValueError(f"Missing required physics parameter: {e.args[0]}")
