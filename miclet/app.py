import threading
from pathlib import Path

import objc
from loguru import logger
from AppKit import (
    NSApplication,
    NSMenu,
    NSMenuItem,
    NSStatusBar,
    NSVariableStatusItemLength,
    NSObject,
    NSTimer,
)

from miclet import config, storage
from miclet.hotkey import HotkeyListener
from miclet.recorder import Recorder
from miclet.popup import PopupWindow


class AppDelegate(NSObject):
    def applicationDidFinishLaunching_(self, notification):
        logger.info("App launched, setting up components")
        # Status bar must be first — if anything below crashes the icon still appears
        self._setup_status_bar()
        self._recorder = Recorder()
        self._popup = PopupWindow.alloc().init()
        self._popup.set_delegate(self)
        self._popup.set_recorder(self._recorder)
        self._recording = False
        self._hotkey = HotkeyListener(
            on_press=self._on_hotkey_press,
            on_release=self._on_hotkey_release,
        )
        storage.cleanup_old_recordings()
        NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            86400.0, self, "dailyCleanup:", None, True
        )
        # Defer both show and hotkey install — app must be fully running first
        NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.1, self, "showPopup:", None, False
        )
        NSTimer.scheduledTimerWithTimeInterval_target_selector_userInfo_repeats_(
            0.2, self, "startHotkey:", None, False
        )
        logger.success("Miclet ready — press Option+Z or click REC to record")

    @objc.python_method
    def _setup_status_bar(self):
        bar = NSStatusBar.systemStatusBar()
        self._status_item = bar.statusItemWithLength_(NSVariableStatusItemLength)
        # Use the button API (macOS 10.10+) — more reliable than setTitle_ on the item
        btn = self._status_item.button()
        btn.setTitle_("🎙")
        logger.debug("Status bar button: {}", btn)

        menu = NSMenu.alloc().init()

        about = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Miclet", None, ""
        )
        about.setEnabled_(False)
        menu.addItem_(about)
        menu.addItem_(NSMenuItem.separatorItem())

        show_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Show Window", "showPopup:", ""
        )
        menu.addItem_(show_item)
        menu.addItem_(NSMenuItem.separatorItem())

        quit_item = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            "Quit", "terminate:", "q"
        )
        menu.addItem_(quit_item)
        self._status_item.setMenu_(menu)
        logger.info("Status bar icon created")

    def showPopup_(self, sender):
        self._popup.showOnMainThread_(None)

    def startHotkey_(self, timer):
        self._hotkey.start()

    @objc.python_method
    def _on_hotkey_press(self):
        if config.RECORDING_MODE == "toggle" and self._recording:
            logger.info("Hotkey pressed — stopping recording (toggle)")
            self._stop_recording()
            return
        if not self._recording:
            logger.info("Hotkey pressed — starting recording")
            self._start_recording()

    @objc.python_method
    def _on_hotkey_release(self):
        if config.RECORDING_MODE == "push_to_talk" and self._recording:
            logger.info("Hotkey released — stopping recording (push-to-talk)")
            self._stop_recording()

    @objc.python_method
    def _start_recording(self):
        self._recording = True
        path = storage.new_recording_path()
        self._popup.set_recording_state(True)
        self._popup.showOnMainThread_(None)
        self._status_item.button().setTitle_("🔴")
        self._recorder.start_recording(path)
        logger.info("Recording started → {}", path.name)

    @objc.python_method
    def _stop_recording(self):
        self._recording = False
        wav_path = self._recorder.stop_recording()
        self._popup.set_recording_state(False)
        self._status_item.button().setTitle_("🎙")
        if wav_path is None:
            logger.warning("No audio captured")
            return
        size = wav_path.stat().st_size
        logger.info("Recording saved: {} ({} bytes)", wav_path.name, size)
        if size > 0:
            threading.Thread(target=self._process, args=(wav_path,), daemon=True).start()
        else:
            logger.warning("Recording was empty, skipping transcription")

    @objc.python_method
    def _process(self, wav_path: Path):
        try:
            logger.info("Transcribing {}", wav_path.name)
            from miclet.transcriber import transcribe
            text = transcribe(wav_path)
            logger.info("Transcript: {!r}", text)
            if text.strip():
                logger.info("Dispatching to agent")
                from miclet.agent import dispatch
                dispatch(text)
                logger.success("Agent dispatch complete")
            else:
                logger.warning("Empty transcript, nothing to dispatch")
        except Exception as exc:
            logger.exception("Error during processing: {}", exc)
            from miclet.actions.notify import send_notification
            send_notification("Miclet error", str(exc))
        finally:
            storage.cleanup_old_recordings()

    def dailyCleanup_(self, timer):
        logger.debug("Running daily recording cleanup")
        storage.cleanup_old_recordings()


def run():
    import signal
    signal.signal(signal.SIGINT, lambda *_: NSApplication.sharedApplication().terminate_(None))

    logger.info("Starting NSApplication run loop")
    app = NSApplication.sharedApplication()
    delegate = AppDelegate.alloc().init()
    app.setDelegate_(delegate)
    app.setActivationPolicy_(1)  # NSApplicationActivationPolicyAccessory — no Dock icon
    app.run()
