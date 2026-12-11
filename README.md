# Kivyx2

There is a long-standing issue in Kivy related to touch handling,
referred to as "The MotionEvent Dispatching Problem" in [Future_of_Kivy_rev1_draft.pdf](./Future_of_Kivy_rev1_draft.pdf).
Kivyx2 is a proof of concept demonstrating a solution to this problem.

[Video footages](https://youtube.com/playlist?list=PLNdhqAjzeEGjWwmitI36h_aGa21Y5MpC4) (May differ from the current state)

<!--
## For those who want to read the PDF

I found it on the Kivy Discord server long time ago, but I can no longer find it.
Since it contains no licensing information, I cannot freely redistribute it.
Reach out to the author to request a copy.

- Author: Terje Skjaeveland (terje@fastmail.com)
- Reviewer: Mathieu Virbel (https://github.com/tito)
- Reviewer: Elliot Garbus (https://github.com/ElliotGarbus)

-->

<!--
Kivyx2 is an experiment to explore whether Kivy widgets can be designed according to the following rules:

- Do not use `touch.grab()`.
  - To avoid missing `on_touch_up` events, listen for `touch.ud["kivyx_touch_up"]`.
  - To avoid missing `on_touch_move` events, directly receive them from the `kivy.core.window.Window`.
- Do not emulate touch events.
  - Widgets like `KXScrollView` immediately dispatch touch events to their children, minimizing input latency.

- A widget that is interested in a touch must listen for its `touch.ud["kivyx_abandon"]` event.
  If the event is fired, the widget must cancel any operations associated with the touch.
- A widget that wants exclusive access to a touch must call its `touch.ud["kivyx_exclusive_access"].claim()` method to notify other widgets.
  - If exclusive access to the touch has already been claimed (i.e. `touch.ud["kivyx_exclusive_access"].has_been_claimed` is True),
    the widget must relinquish it.
- A widget that is interested in a touch and may later claim exclusive access must listen for the `touch.ud["kivyx_exclusive_access"]` event.
  This allows the widget to perform other tasks while still being able to react when another widget claims exclusive access.

```python
import asynckivy as ak

async def touch_handler(self, touch):
    async with ak.move_on_when(touch.ud["kivyx_abandon"].wait()):
        ex_access = touch.ud["kivyx_exclusive_access"]
        async with ak.move_on_when(ex_access.wait_for_someone_to_claim()):
            # Monitor touch movements to detect gestures while listening for exclusive access claims
            ...
        if ex_access.has_been_claimed:
            return

        # No one has claimed exclusive access yet so you can safely claim it.
        ex_access.claim(self)

        # Do whatever you want with the touch.
        ...
```

For instance, when a user places a finger on a `KXScrollView` widget,
it begins not only tracking the finger's movement but also listening for the `touch.ud["kivyx_exclusive_access"]` event.
At this point, the `KXScrollView` cannot immediately claim exclusive access to the touch, as the gesture may not yet be identified as a scrolling gesture.
Then, if the finger travels a certain distance before any other widget claims exclusive access,
the `KXScrollView` will recognize the touch as a scrolling gesture, claim exclusive access, and begin scrolling.
-->

## A major drawback

This library introduces a new convention for handling touch events.
You should expect that widgets following Kivy's standard convention for handling touch events may not work well with this library.

## Tested on

- CPython 3.11 + Kivy 2.3
- CPython 3.12 + Kivy 2.3
- CPython 3.13 + Kivy 2.3
- CPython 3.14 + Kivy 2.3
- CPython 3.14 + Kivy [`c8e1f5f`](https://github.com/kivy/kivy/tree/c8e1f5f25802924e92f4f7f41851c9669778359e)

## Notes

- When using Kivy 2.3.2 or earlier, use `kivyx.utils.touchring` instead of `kivy.modules.touchring` because of [this issue](https://github.com/kivy/kivy/issues/9078).

  ```python
  import asynckivy as ak
  from kivyx.utils.touchring import enable_touch_ring

  ak.managed_start(enable_touch_ring())
  ```
