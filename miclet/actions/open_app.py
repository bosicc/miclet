import subprocess


def open_application(app_name: str) -> None:
    subprocess.run(
        ["osascript", "-e", f'tell application "{_esc(app_name)}" to activate'],
        check=False,
    )


def _esc(s: str) -> str:
    return s.replace('"', '\\"')
