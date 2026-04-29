import time

import Quartz


def type_text(text: str) -> None:
    """Synthesize keyboard events to type text into the focused app."""
    for char in text:
        _type_char(char)
        time.sleep(0.005)


def _type_char(char: str) -> None:
    src = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateHIDSystemState)
    # key down
    down = Quartz.CGEventCreateKeyboardEvent(src, 0, True)
    Quartz.CGEventKeyboardSetUnicodeString(down, len(char), char)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
    # key up
    up = Quartz.CGEventCreateKeyboardEvent(src, 0, False)
    Quartz.CGEventKeyboardSetUnicodeString(up, len(char), char)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)
