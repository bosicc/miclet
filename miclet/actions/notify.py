import subprocess


def send_notification(title: str, body: str) -> None:
    script = (
        f'display notification "{_esc(body)}" with title "{_esc(title)}"'
    )
    subprocess.run(["osascript", "-e", script], check=False)


def _esc(s: str) -> str:
    return s.replace('"', '\\"').replace("\\", "\\\\")
