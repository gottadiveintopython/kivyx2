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
        # We need to be careful here because we are violating the single-ownership model of Kivy's graphics tree:
        # 'sticky_widget.canvas' belongs to 'overlay' in addtion to its origianl parent.
        # To avoid overwriting 'sticky_widget.canvas.parent', we need to manipulate the children list directly.
        # https://github.com/kivy/kivy/issues/9220
        overlay.children.append(sticky_widget.canvas)
        defer(overlay.children.remove, sticky_widget.canvas)
        overlay.add(translate_back := Translate())

        draw_target = sv.canvas.after
        # draw_target.add(overlay)
        defer(draw_target.remove, overlay)

        f = partial(_update_overlay, sv, draw_target, sticky_widget, overlay, translate, translate_back)
        with pyle.throttle_rule(f, eager=True, delay=-1):
            yield


def _update_overlay(sv: KXScrollView, draw_target: InstructionGroup, sticky_widget, overlay, translate, translate_back, dt):
    currently_displayed = overlay in draw_target.children
    if sticky_widget.top + sv.content_y > sv.height:
        if not currently_displayed:
            print("start sticking")
            draw_target.add(overlay)
        offset_y = sv.top - sticky_widget.top
        translate.y = offset_y
        translate_back.y = -offset_y
    elif currently_displayed:
        print("stop sticking")
        draw_target.remove(overlay)


if __name__ == "__main__":
    SampleApp(title="Sticky Scroll").run()
