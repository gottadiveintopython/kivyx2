__all__ = ("enable_touch_highlight_effect", )

from collections.abc import Callable, Sequence
from functools import partial
from contextlib import ExitStack

from kivy.utils import get_color_from_hex
from kivy.animation import AnimationTransition
from kivy.graphics import Color, InstructionGroup, Rectangle, PushMatrix, PopMatrix, Translate
from kivy.input.motionevent import MotionEvent
from kivy.uix.widget import Widget
import asynckivy as ak
from asynckivy import anim_attrs, open_nursery, sync_attr, wait_any, sleep_forever

from kivyx.touch_filters import is_colliding_and_not_wheel


async def enable_touch_highlight_effect(
    widget, *,
    relative_coordinates=False,
    touch_filter: Callable[[Widget, MotionEvent], bool]=is_colliding_and_not_wheel,
    fadeout_duration=.2,
    fadeout_curve="linear",
    color: str | Sequence[float]="#FFFFFF44",
    fadeout_on_claim=True,
):
    '''
    Displays a solid color overlay on ``widget`` in response to touches until the returned coroutine is cancelled.

    :param relative_coordinates:
        Set this to True if the widget uses relative coordinates
        (e.g. :class:`~kivy.uix.relativelayout.RelativeLayout`).

    :param touch_filter:
        Any touch whose ``on_touch_down`` event does not pass this filter is ignored.
        Defaults to :func:`~kivyx.touch_filters.is_colliding_and_not_wheel`.

    :param fadeout_duration:
        The time it takes for an overlay to fade out.

    :param fadeout_curve:
        The easing curve used for the overlay fade-out.”.

    :param color:
        The color of the overlays. Can be a hex string or an RGBA sequence.

    :param fadeout_on_claim:
        If True (the default), overlays begin fading out when exclusive access to their corresponding
        touches is claimed. If False, overlays begin fading out only when their corresponding touches end.
    '''
    with ExitStack() as stack:
        root_pane = InstructionGroup()
        if relative_coordinates:
            overlay_pane = root_pane
        else:
            overlay_pane = InstructionGroup()
            add = root_pane.add
            add(PushMatrix())
            add(translate := Translate(*widget.pos))
            add(overlay_pane)
            add(PopMatrix())
            stack.enter_context(sync_attr((widget, "pos"), (translate, "xy")))
        # widgetがKv言語にてstencilを使用している場合にその範囲内で描画したいのでこの位置に挿入
        widget.canvas.after.insert(0, root_pane)
        stack.callback(widget.canvas.after.remove, root_pane)

        on_touch_down = partial(ak.event, widget, "on_touch_down", filter=touch_filter)
        spawn_overlay = partial(
            _spawn_overlay,
            widget,
            overlay_pane,
            get_color_from_hex(color) if isinstance(color, str) else color,
            getattr(AnimationTransition, fadeout_curve),
            fadeout_duration,
            fadeout_on_claim,
        )
        async with open_nursery() as nursery:
            while True:
                __, touch = await on_touch_down()
                nursery.start(spawn_overlay(touch))


async def _spawn_overlay(
    widget,
    overlay_pane,
    color,
    fadeout_curve,
    fadeout_duration,
    fadeout_on_claim,
    touch,
):
    ig = InstructionGroup()
    ig.add(color := Color(*color))
    ig.add(rect := Rectangle(size=widget.size))
    overlay_pane.add(ig)
    try:
        with sync_attr((widget, "size"), (rect, "size")):
            ud = touch.ud
            await wait_any(
                ud["kivyx_touch_up"].wait(),
                ud["kivyx_abandon"].wait(),
                ud["kivyx_exclusive_access"].wait_for_someone_to_claim() if \
                    fadeout_on_claim else sleep_forever(),
            )
            await anim_attrs(color, a=0., duration=fadeout_duration, transition=fadeout_curve)
    finally:
        overlay_pane.remove(ig)
