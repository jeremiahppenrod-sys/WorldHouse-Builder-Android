"""Offline tutorial video with an image-slide fallback for Android devices.

This popup never changes the user's house or needs internet access.
"""
from pathlib import Path

from kivy.clock import Clock
from kivy.core.video import Video as VideoCore
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.video import Video

from tutorial_content import STEP_SECONDS, TUTORIAL_STEPS

ASSETS = Path(__file__).resolve().parent / 'assets'


class WalkthroughPopup(Popup):
    """24.5-second illustrated MP4; PNG slides when video codecs are absent."""

    def __init__(self, **kwargs):
        super().__init__(title='WorldHouse | Video Walkthrough',
                         size_hint=(.96, .96), auto_dismiss=False,
                         separator_color=(.35, .84, .73, 1), **kwargs)
        self.index = 0
        self.elapsed = 0.0
        self.playing = True
        self.video = None
        self.slide = None
        self._timer = None
        self._video_check = None

        panel = BoxLayout(orientation='vertical', spacing=dp(6), padding=dp(7))
        with panel.canvas.before:
            Color(.06, .10, .15, 1)
            backdrop = Rectangle(pos=panel.pos, size=panel.size)
        panel.bind(pos=lambda w, *_: setattr(backdrop, 'pos', w.pos),
                   size=lambda w, *_: setattr(backdrop, 'size', w.size))
        self.viewer = BoxLayout()
        panel.add_widget(self.viewer)
        self.caption = Label(text='', size_hint_y=None, height=dp(37), font_size=dp(13),
                             color=(.94, .98, .97, 1), valign='middle', halign='center',
                             shorten=True)
        self.caption.bind(size=lambda obj, *_: setattr(obj, 'text_size', obj.size))
        panel.add_widget(self.caption)
        controls = BoxLayout(size_hint_y=None, height=dp(43), spacing=dp(7))
        controls.add_widget(self._button('Replay', self.replay))
        self.pause_button = self._button('Pause', self.pause_resume)
        controls.add_widget(self.pause_button)
        controls.add_widget(self._button('Next tip', self.next_tip))
        controls.add_widget(self._button('Close', self.dismiss))
        panel.add_widget(controls)
        self.content = panel

        movie = ASSETS / 'walkthrough.mp4'
        if movie.is_file() and VideoCore is not None:
            try:
                self.video = Video(source=str(movie), state='play',
                                   options={'eos': 'loop'},
                                   size_hint=(1, 1), allow_stretch=True)
                self.viewer.add_widget(self.video)
                # Some Kivy Android builds have no supported video provider.
                self._video_check = Clock.schedule_once(self._verify_video, 5)
            except Exception:
                self._fallback()
        else:
            self._fallback()
        self._timer = Clock.schedule_interval(self._tick, .25)
        self._set_caption()
        self.bind(on_dismiss=self._cleanup)

    def _button(self, title, action):
        b = Button(text=title, font_size=dp(13), bold=True,
                   background_normal='', background_down='',
                   background_color=(.12, .32, .37, 1),
                   color=(.94, .98, .97, 1))
        b.bind(on_release=lambda *_: action())
        return b

    def _verify_video(self, *_):
        self._video_check = None
        if self.video is not None and self.video.texture is None:
            self._fallback()

    def _fallback(self):
        """Use readable guided frames instead of a blank/failed MP4 player."""
        if self._video_check is not None:
            self._video_check.cancel()
            self._video_check = None
        if self.video is not None:
            try:
                self.video.state = 'stop'
            except Exception:
                pass
        self.video = None
        self.viewer.clear_widgets()
        self.slide = Image(allow_stretch=True, keep_ratio=True)
        self.viewer.add_widget(self.slide)
        self._show_frame()

    def _show_frame(self):
        if self.slide is not None:
            frame = ASSETS / 'tutorial_frames' / f'step_{self.index + 1}.png'
            if frame.is_file():
                self.slide.source = str(frame)
                self.slide.reload()
            else:
                self.slide.source = ''

    def _set_caption(self):
        title, instruction = TUTORIAL_STEPS[self.index]
        prefix = 'Video' if self.video is not None else 'Guided slides'
        self.caption.text = f'{prefix} | {self.index + 1}/{len(TUTORIAL_STEPS)} | {title}: {instruction}'

    def _tick(self, dt):
        if not self.playing:
            return
        old_index = self.index
        if self.video is not None:
            position = max(0, float(self.video.position or 0))
            self.index = min(len(TUTORIAL_STEPS) - 1, int(position // STEP_SECONDS))
        else:
            self.elapsed = (self.elapsed + dt) % (len(TUTORIAL_STEPS) * STEP_SECONDS)
            self.index = min(len(TUTORIAL_STEPS) - 1, int(self.elapsed // STEP_SECONDS))
            if old_index != self.index:
                self._show_frame()
        if old_index != self.index:
            self._set_caption()

    def pause_resume(self):
        self.playing = not self.playing
        self.pause_button.text = 'Pause' if self.playing else 'Play'
        if self.video is not None:
            self.video.state = 'play' if self.playing else 'pause'

    def replay(self):
        self.index = 0
        self.elapsed = 0.0
        self.playing = True
        self.pause_button.text = 'Pause'
        if self.video is not None:
            self.video.seek(0)
            self.video.state = 'play'
        else:
            self._show_frame()
        self._set_caption()

    def next_tip(self):
        # Manual tip navigation also works on devices lacking an MP4 decoder.
        if self.video is not None:
            self._fallback()
        self.index = (self.index + 1) % len(TUTORIAL_STEPS)
        self.elapsed = self.index * STEP_SECONDS
        self._show_frame()
        self._set_caption()

    def _cleanup(self, *_):
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None
        if self._video_check is not None:
            self._video_check.cancel()
            self._video_check = None
        if self.video is not None:
            self.video.state = 'stop'
