import urllib.parse

from AppKit import NSWorkspace, NSURL


def web_search(query: str) -> None:
    encoded = urllib.parse.quote(query)
    url_str = f"https://www.google.com/search?q={encoded}"
    url = NSURL.URLWithString_(url_str)
    NSWorkspace.sharedWorkspace().openURL_(url)
