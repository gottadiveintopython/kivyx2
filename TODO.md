# KXScrollView

- Align its behavior with the official (Kivy 3.0.0) implementation.
- ScrollViewの領域外にスクロールバーを置けるようにする。
- ~~`effects` モジュールを `Carousel` を見据えた設計にする。~~
- sticky scroll
- Needs significant refactoring.
- Needs a lot of unit tests
- Improve the accuracy of the `scroll_by_distance` method.
- ユーザースクロールから速度を算出する際に抵抗を考慮する。

# Drag & Drop

- Needs unit tests

# Touch Ripple Effect

- Revive the `allow_multiple` parameter when coming up with a clean implementation.
  - It was removed in [#25](https://github.com/gottadiveintopython/kivyx2/pull/25)
  - `allow_multiple` が偽の時、指を離して波紋が消えている最中にまた指を置いた際に次の波紋が出るようにしたいが、それを**綺麗**に実装する方法が思いつかない。

# etc

```python
class EventDispatcher:
    def dispatch(self, event_type, *largs, **kwargs):
        ...
```

- Add `Splitter`
- Look into `kivy.eventmanager` and use it if appropriate.
- Add `Carousel`.
- Properly document `CancellableTimer`
- ~~Add a custom touch ring, as `kivy.modules.touchring` is broken in Kivy 2.x.~~
- Follow the Kivy 3.0 naming conventions. For example, `active` -> `activated`.
