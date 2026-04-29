import math
import random
import time as _time

import objc
from loguru import logger
from AppKit import (
    NSObject,
    NSPanel,
    NSView,
    NSButton,
    NSColor,
    NSBezierPath,
    NSMakeRect,
    NSScreen,
    NSFont,
    NSTimer,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorStationary,
    NSFloatingWindowLevel,
    NSBackingStoreBuffered,
)

PANEL_W = 320
PANEL_H = 110
N_BARS = 20
BAR_W = 7
BAR_GAP = 3
TIMER_HZ = 30
BTN_H = 32
BTN_W = 110
V_PAD = 12
CORNER_R = 16.0


class _RoundedBackgroundView(NSView):
    def drawRect_(self, rect):
        NSColor.colorWithRed_green_blue_alpha_(0.102, 0.102, 0.102, 0.97).setFill()
        path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            self.bounds(), CORNER_R, CORNER_R
        )
        path.fill()


class WaveformView(NSView):
    def initWithFrame_(self, frame):
        self = objc.super(WaveformView, self).initWithFrame_(frame)
        if self is None:
            return None
        self._recording = False
        self._recorder = None
        self._bar_heights = [4.0] * N_BARS
        self._bar_noise = [random.random() for _ in range(N_BARS)]
        self._noise_targets = [random.random() for _ in range(N_BARS)]
        return self

    def set_recording(self, flag: bool):
        self._recording = flag

    def set_recorder(self, recorder):
        self._recorder = recorder

    def tick_(self, timer):
        max_h = self.bounds().size.height - V_PAD * 2

        if self._recording and self._recorder is not None:
            amp = self._recorder.amplitude
            base = min(amp * 280.0, 1.0)
            for i in range(N_BARS):
                if random.random() < 0.25:
                    self._noise_targets[i] = random.random()
                self._bar_noise[i] += 0.35 * (self._noise_targets[i] - self._bar_noise[i])
                h = max_h * (0.05 + 0.95 * base) * (0.65 + 0.35 * self._bar_noise[i])
                self._bar_heights[i] += 0.45 * (h - self._bar_heights[i])
        else:
            t = _time.monotonic()
            for i in range(N_BARS):
                phase = t * 1.8 + i * 0.45
                target = 4.0 + 9.0 * (0.5 + 0.5 * math.sin(phase))
                self._bar_heights[i] += 0.25 * (target - self._bar_heights[i])

        self.setNeedsDisplay_(True)

    def drawRect_(self, rect):
        NSColor.clearColor().setFill()
        NSBezierPath.fillRect_(self.bounds())

        w = self.bounds().size.width
        h = self.bounds().size.height
        total_w = N_BARS * BAR_W + (N_BARS - 1) * BAR_GAP
        start_x = (w - total_w) / 2.0

        if self._recording:
            NSColor.colorWithRed_green_blue_alpha_(0.22, 0.92, 0.44, 1.0).setFill()
        else:
            NSColor.colorWithRed_green_blue_alpha_(0.22, 0.92, 0.44, 0.45).setFill()

        for i, bar_h in enumerate(self._bar_heights):
            bh = max(bar_h, 3.0)
            x = start_x + i * (BAR_W + BAR_GAP)
            y = (h - bh) / 2.0
            path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
                NSMakeRect(x, y, BAR_W, bh), 3.0, 3.0
            )
            path.fill()


class PopupWindow(NSObject):
    def init(self):
        self = objc.super(PopupWindow, self).init()
        if self is None:
            return None
        self._panel = None
        self._waveform_view = None
        self._button = None
        self._timer = None
        self._recording = False
        self._delegate = None
        self._recorder = None
        return self

    @objc.python_method
    def set_delegate(self, delegate):
        self._delegate = delegate

    @objc.python_method
    def set_recorder(self, recorder):
        self._recorder = recorder
        if self._waveform_view is not None:
            self._waveform_view.set_recorder(recorder)

    @objc.python_method
    def set_recording_state(self, recording: bool):
        self._recording = recording
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "applyRecordingState:", None, False
        )

    @objc.python_method
    def show(self):
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "showOnMainThread:", None, False
        )

    @objc.python_method
    def hide(self):
        pass  # window stays open until Quit

    def showOnMainThread_(self, _):
        from AppKit import NSApplication
        if self._panel is None:
            self._build_panel()
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        self._panel.makeKeyAndOrderFront_(None)
        self._panel.orderFrontRegardless()
        logger.debug("Panel visible: {}, level: {}", self._panel.isVisible(), self._panel.level())

    def applyRecordingState_(self, _):
        if self._waveform_view:
            self._waveform_view.set_recording(self._recording)
        if self._button:
            self._button.setTitle_("■  STOP" if self._recording else "⏺  REC")

    def toggleRecording_(self, sender):
        if self._delegate is None:
            return
        if self._recording:
            self._delegate._stop_recording()
        else:
            self._delegate._start_recording()

    @objc.python_method
    def _build_panel(self):
        screen = NSScreen.mainScreen()
        # visibleFrame excludes menu bar and Dock
        vf = screen.visibleFrame()
        x = vf.origin.x + (vf.size.width - PANEL_W) / 2
        # Position near top of visible area
        y = vf.origin.y + vf.size.height - PANEL_H - 20

        panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x, y, PANEL_W, PANEL_H),
            0,  # NSWindowStyleMaskBorderless
            NSBackingStoreBuffered,
            False,
        )
        panel.setLevel_(NSFloatingWindowLevel + 3)
        panel.setOpaque_(False)
        panel.setBackgroundColor_(NSColor.clearColor())
        panel.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorStationary
        )
        panel.setHasShadow_(True)
        panel.setMovableByWindowBackground_(True)
        panel.setIgnoresMouseEvents_(False)

        content = _RoundedBackgroundView.alloc().initWithFrame_(
            NSMakeRect(0, 0, PANEL_W, PANEL_H)
        )
        panel.setContentView_(content)

        # waveform view — upper portion
        wv_y = BTN_H + V_PAD * 2
        wv_h = PANEL_H - wv_y - V_PAD
        wv = WaveformView.alloc().initWithFrame_(
            NSMakeRect(0, wv_y, PANEL_W, wv_h)
        )
        wv.set_recorder(self._recorder)
        content.addSubview_(wv)
        self._waveform_view = wv

        # REC/STOP button — bottom center
        btn_x = (PANEL_W - BTN_W) / 2
        btn = NSButton.alloc().initWithFrame_(
            NSMakeRect(btn_x, V_PAD, BTN_W, BTN_H)
        )
        btn.setTitle_("⏺  REC")
        btn.setBezelStyle_(12)  # NSBezelStyleRoundRect — pill shape
        btn.setTarget_(self)
        btn.setAction_("toggleRecording:")
        btn.setFont_(NSFont.boldSystemFontOfSize_(13.0))
        content.addSubview_(btn)
        self._button = btn

        # animation timer on main run loop
        self._timer = NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            1.0 / TIMER_HZ,
            wv,
            "tick:",
            None,
            True,
        )

        self._panel = panel
        logger.debug("Popup panel built at ({}, {})", x, y)
