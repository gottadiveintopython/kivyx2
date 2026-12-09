# KXScrollView

- Align its behavior with the official (Kivy 3.0.0) implementation.
- ScrollViewの領域外にスクロールバーを置けるようにする。
- ~~`effects` モジュールを `Carousel` を見据えた設計にする。~~
- sticky scroll
- Needs significant refactoring.
- Needs a lot of unit tests

# Drag & Drop

- Needs unit tests

# Touch Ripple Effect

- Revive the `allow_multiple` parameter when coming up with a clean implementation.
  - `allow_multiple` が偽の時、指を離して波紋が消えている最中にまた指を置いた際に次の波紋が出るようにしたいが、それを**綺麗**に実装する方法が思いつかない。

# etc

- ~~`drag_timeout` や `scroll_distance` の初期値を格納するmoduleを作る。~~

```python
class EventDispatcher:
    def dispatch(self, event_type, *largs, **kwargs):
        ...
```

- ~~Add a Kivy 3.0.0 `ButtonBehavior` equivalent.~~
- Add `enable_touch_highlight_effect`
- ~~Rename `KXButton` to `KXRippleButton`, and add no-ripple `KXButton`~~
- Add `Splitter`
- Look into `kivy.eventmanager` and use it if appropriate.
- Add `Carousel`.
- Properly document `CancellableTimer`
- ~~Add `Drawer`.~~
- ~~Add a custom touch ring, as `kivy.modules.touchring` is broken in Kivy 2.x.~~
