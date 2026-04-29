import subprocess


def create_reminder(title: str, due_date: str = "") -> None:
    if due_date:
        script = (
            f'tell application "Reminders"\n'
            f'  set r to make new reminder\n'
            f'  set name of r to "{_esc(title)}"\n'
            f'  set remind me date of r to date "{_esc(due_date)}"\n'
            f'end tell'
        )
    else:
        script = (
            f'tell application "Reminders"\n'
            f'  set r to make new reminder\n'
            f'  set name of r to "{_esc(title)}"\n'
            f'end tell'
        )
    subprocess.run(["osascript", "-e", script], check=False)


def _esc(s: str) -> str:
    return s.replace('"', '\\"')
