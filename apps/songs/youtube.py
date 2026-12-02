"""Reading a YouTube link (decision 0017).

A song that isn't on Spotify may have a YouTube video. CHORD keeps only the
video's ID and plays it in YouTube's own player: it never calls YouTube
itself, and never downloads or stores the video or its sound.
"""

import re
from urllib.parse import parse_qs, urlsplit

VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "music.youtube.com",
    "www.youtube-nocookie.com",
}
SHORT_HOSTS = {"youtu.be", "www.youtu.be"}
# Addresses that hold the video's ID in their path: /shorts/<id>.
PATHS = ("embed", "live", "shorts", "v")


def video_id(link):
    """The video's ID in a YouTube link, or "" when it isn't a link to one
    video."""
    link = link.strip()
    if "://" not in link:
        link = f"https://{link}"
    try:
        parts = urlsplit(link)
        host = (parts.hostname or "").lower()
    except ValueError:
        return ""
    if parts.scheme not in ("http", "https"):
        return ""
    path = [piece for piece in parts.path.split("/") if piece]
    found = ""
    if host in SHORT_HOSTS:
        found = path[0] if path else ""
    elif host in HOSTS and path == ["watch"]:
        found = parse_qs(parts.query).get("v", [""])[0]
    elif host in HOSTS and len(path) > 1 and path[0] in PATHS:
        found = path[1]
    return found if VIDEO_ID.fullmatch(found) else ""


def watch_url(video):
    return f"https://www.youtube.com/watch?v={video}"


def embed_url(video):
    """YouTube's own player, in its mode that sets no cookies until the
    video is played."""
    return f"https://www.youtube-nocookie.com/embed/{video}"
