import objc
from AppKit import (
    NSObject,
    NSPanel,
    NSScreen,
    NSColor,
    NSTextField,
    NSFont,
    NSView,
    NSBezierPath,
    NSMakeRect,
    NSWindowCollectionBehaviorCanJoinAllSpaces,
    NSWindowCollectionBehaviorStationary,
    NSFloatingWindowLevel,
)

WIDTH = 130
HEIGHT = 32
DOT_SIZE = 10
PADDING = 10


class _IndicatorView(NSView):
    def drawRect_(self, rect):
        # pill background
        NSColor.colorWithRed_green_blue_alpha_(0.1, 0.1, 0.1, 0.88).setFill()
        pill = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            self.bounds(), HEIGHT / 2, HEIGHT / 2
        )
        pill.fill()

        # red dot
        dot_x = PADDING
        dot_y = (HEIGHT - DOT_SIZE) / 2
        NSColor.colorWithRed_green_blue_alpha_(1.0, 0.2, 0.2, 1.0).setFill()
        dot = NSBezierPath.bezierPathWithOvalInRect_(
            NSMakeRect(dot_x, dot_y, DOT_SIZE, DOT_SIZE)
        )
        dot.fill()


class RecordingIndicator(NSObject):
    def init(self):
        self = objc.super(RecordingIndicator, self).init()
        if self is None:
            return None
        self._panel = None
        return self

    def _build_panel(self):
        screen = NSScreen.mainScreen()
        frame = screen.frame()
        x = (frame.size.width - WIDTH) / 2
        y = frame.size.height - HEIGHT - 40  # near top center

        panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x, y, WIDTH, HEIGHT),
            0,   # NSWindowStyleMaskBorderless
            2,   # NSBackingStoreBuffered
            False,
        )
        panel.setLevel_(NSFloatingWindowLevel + 3)
        panel.setOpaque_(False)
        panel.setBackgroundColor_(NSColor.clearColor())
        panel.setCollectionBehavior_(
            NSWindowCollectionBehaviorCanJoinAllSpaces
            | NSWindowCollectionBehaviorStationary
        )
        panel.setIgnoresMouseEvents_(True)
        panel.setHasShadow_(False)

        # custom view
        view = _IndicatorView.alloc().initWithFrame_(NSMakeRect(0, 0, WIDTH, HEIGHT))
        panel.setContentView_(view)

        # label
        label = NSTextField.alloc().initWithFrame_(
            NSMakeRect(PADDING + DOT_SIZE + 6, 0, WIDTH - PADDING * 2 - DOT_SIZE - 6, HEIGHT)
        )
        label.setStringValue_("Recording…")
        label.setEditable_(False)
        label.setBordered_(False)
        label.setDrawsBackground_(False)
        label.setTextColor_(NSColor.whiteColor())
        label.setFont_(NSFont.systemFontOfSize_(12.0))
        label.setAlignment_(0)  # NSTextAlignmentLeft
        view.addSubview_(label)

        return panel

    def show(self):
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "showOnMainThread:", None, False
        )

    def hide(self):
        self.performSelectorOnMainThread_withObject_waitUntilDone_(
            "hideOnMainThread:", None, False
        )

    def showOnMainThread_(self, _):
        if self._panel is None:
            self._panel = self._build_panel()
        self._panel.orderFrontRegardless()

    def hideOnMainThread_(self, _):
        if self._panel:
            self._panel.orderOut_(None)
