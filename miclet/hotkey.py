import threading
from typing import Callable

import Quartz
from loguru import logger

from miclet import config


class HotkeyListener:
    def __init__(self, on_press: Callable, on_release: Callable):
        self._on_press = on_press
        self._on_release = on_release
        self._pressed = False

    def start(self):
        import os, sys
        exe = os.path.realpath(sys.executable)
        logger.info("Starting hotkey listener (Option+Z, keycode=0x{:02X})", config.HOTKEY_KEYCODE)
        logger.info("Process executable: {}", exe)
        logger.info("Add THIS path to System Settings → Privacy & Security → Accessibility: {}", exe)
        self._check_accessibility()
        self._install_tap()

    def _check_accessibility(self):
        options = {Quartz.kAXTrustedCheckOptionPrompt: True}
        trusted = Quartz.AXIsProcessTrustedWithOptions(options)
        if trusted:
            logger.success("Accessibility permission granted")
        else:
            logger.warning(
                "Accessibility NOT granted — hotkey will not work. "
                "Grant access in System Settings > Privacy & Security > Accessibility, then restart."
            )

    def _install_tap(self):
        mask = (
            Quartz.CGEventMaskBit(Quartz.kCGEventKeyDown)
            | Quartz.CGEventMaskBit(Quartz.kCGEventKeyUp)
        )
        tap = Quartz.CGEventTapCreate(
            Quartz.kCGHIDEventTap,
            Quartz.kCGHeadInsertEventTap,
            Quartz.kCGEventTapOptionDefault,
            mask,
            self._callback,
            None,
        )
        if not tap:
            logger.error(
                "CGEventTapCreate returned None — Accessibility permission missing or denied."
            )
            return

        source = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
        # Attach to the MAIN run loop (driven by NSApplication), not a background thread
        main_loop = Quartz.CFRunLoopGetMain()
        Quartz.CFRunLoopAddSource(main_loop, source, Quartz.kCFRunLoopCommonModes)
        Quartz.CGEventTapEnable(tap, True)
        self._tap = tap
        logger.success("CGEventTap installed on main run loop — listening for Option+Z")
        logger.debug(
            "Watching for keycode=0x{:02X} with flag kCGEventFlagMaskAlternate=0x{:08X}",
            config.HOTKEY_KEYCODE,
            Quartz.kCGEventFlagMaskAlternate,
        )

    def _callback(self, proxy, event_type, event, refcon):
        keycode = Quartz.CGEventGetIntegerValueField(
            event, Quartz.kCGKeyboardEventKeycode
        )
        flags = Quartz.CGEventGetFlags(event)
        alt_held = bool(flags & Quartz.kCGEventFlagMaskAlternate)

        logger.debug("Key event type={} keycode=0x{:02X} alt={}", event_type, keycode, alt_held)

        if keycode == config.HOTKEY_KEYCODE and alt_held:
            if event_type == Quartz.kCGEventKeyDown and not self._pressed:
                self._pressed = True
                logger.debug("Option+Z keyDown — firing on_press")
                threading.Thread(target=self._on_press, daemon=True).start()
                return None  # suppress
            elif event_type == Quartz.kCGEventKeyUp and self._pressed:
                self._pressed = False
                logger.debug("Option+Z keyUp — firing on_release")
                threading.Thread(target=self._on_release, daemon=True).start()
                return None  # suppress

        return event
