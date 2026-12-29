from contextlib import ExitStack, contextmanager
from functools import partial

from kivy.app import App
from kivy.lang import Builder
from kivy.graphics import Translate, InstructionGroup
from kivy_garden import pyle

from kivyx.uix.button import KXButton
from kivyx.uix.scrollview import KXScrollView


KV_CODE = r'''
KXScrollView:
    do_scroll_x: False
    BoxLayout:
        id: container
        orientation: "vertical"
        size_hint_y: None
        height: self.minimum_height
        spacing: "10dp"
        padding: "10dp"
'''


class SampleApp(App):
    def build(self):
        root = sv =Builder.load_string(KV_CODE)

        add_widget = sv.ids.container.add_widget
        for i in range(10):
            add_widget(KXButton(text=str(i), font_size="30dp", size_hint_y=None, height="80dp"))
        sticky_button = KXButton(text="I'm sticky", font_size="30dp", size_hint_y=None, height="80dp",
                                 bold=True, background_color="#99AA17", color="#000000")
        add_widget(sticky_button)
        for i in range(10, 20):
            add_widget(KXButton(text=str(i), font_size="30dp", size_hint_y=None, height="80dp"))
        cm = enable_sticky_scroll(sv, sticky_button)
        cm.__enter__()
        self._disable_sticky_scroll = cm.__exit__
        return root


@contextmanager
def enable_sticky_scroll(sv: KXScrollView, sticky_widget):
    '''
    A naive implementation of sticky scrolling that only works for a specific widget subtree.
    '''
    with ExitStack() as stack:
        defer = stack.callback

        overlay = InstructionGroup()
        overlay.add(translate := Translate())

        # To avoid overwriting 'sticky_widget.canvas.parent', directly manipulates the children list.
        # https://github.com/kivy/kivy/issues/9220
        overlay.children.append(sticky_widget.canvas)
        defer(overlay.children.remove, sticky_widget.canvas)
        overlay.add(translate_back := Translate())

        overlay_parent = sv.canvas.after
        # overlay_parent.add(overlay)
        defer(overlay_parent.remove, overlay)

        f = partial(_update_overlay, sv, overlay_parent, sticky_widget, overlay, translate, translate_back)
        with pyle.throttle_rule(f, eager=True, delay=-1):
            yield


def _update_overlay(sv: KXScrollView, overlay_parent, sticky_widget, overlay, translate, translate_back, dt):
    displayed = overlay in overlay_parent.children
    if sticky_widget.top + sv.content_y > sv.height:
        if not displayed:
            print("start sticking")
            overlay_parent.add(overlay)
        offset_y = sv.top - sticky_widget.top
        translate.y = offset_y
        translate_back.y = -offset_y
    elif displayed:
        print("stop sticking")
        overlay_parent.remove(overlay)


if __name__ == "__main__":
    SampleApp(title="Sticky Scroll").run()
