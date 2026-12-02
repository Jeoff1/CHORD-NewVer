"""The MP3 a church uploads for a song that isn't on Spotify (decision 0018).

The file is checked (a real MP3, not too big) and kept privately: it has no
public address, and reaches a browser only through a view that asks
``may_listen``. It is never read for anything but playing, never model input
and never logged.
"""

from django.core.exceptions import ValidationError

from apps.core.storage import random_upload_name

MAX_BYTES = 15 * 1024 * 1024
CONTENT_TYPE = "audio/mpeg"
# How far after the file's tags the sound must start.
SEARCH_BYTES = 128 * 1024
# This many frames in a row make it an MP3 and not a lucky match.
FRAMES_IN_A_ROW = 3

# kbit/s by the header's bitrate number, for MPEG 1 and for MPEG 2 and 2.5.
BITRATES_1 = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
BITRATES_2 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)
# Samples a second by the header's version and rate numbers.
RATES = {
    3: (44100, 48000, 32000),
    2: (22050, 24000, 16000),
    0: (11025, 12000, 8000),
}
NOT_MP3 = "This file isn't an MP3. Save the song as an MP3 and choose it again."


def upload_to(instance, filename):
    return random_upload_name("songs", filename)


def check(upload):
    """Refuse a file that isn't an MP3 or is too big."""
    if not upload.name.lower().endswith(".mp3"):
        raise ValidationError("Choose an MP3 file.")
    if upload.size > MAX_BYTES:
        raise ValidationError("The MP3 must be 15 MB or smaller.")
    if not is_mp3(upload):
        raise ValidationError(NOT_MP3)


def is_mp3(file):
    """Whether the file's contents are MP3 sound, whatever its name says."""
    file.seek(0)
    head = file.read(10)
    start = 0
    if len(head) == 10 and head[:3] == b"ID3":
        # The tag's length, seven bits to a byte.
        start = 10
        for shift, byte in zip((21, 14, 7, 0), head[6:]):
            start += (byte & 0x7F) << shift
    file.seek(start)
    data = file.read(SEARCH_BYTES)
    file.seek(0)
    place = data.find(b"\xff")
    while place >= 0:
        if _frames_from(data, place):
            return True
        place = data.find(b"\xff", place + 1)
    return False


def _frames_from(data, place):
    for _ in range(FRAMES_IN_A_ROW):
        length = _frame_length(data[place : place + 4])
        if not length:
            return False
        place += length
    return True


def _frame_length(header):
    """The bytes in the MP3 frame with this header, or 0 when it is none."""
    if len(header) < 4 or header[0] != 0xFF or header[1] & 0xE0 != 0xE0:
        return 0
    version, layer = (header[1] >> 3) & 3, (header[1] >> 1) & 3
    bitrate, rate = header[2] >> 4, (header[2] >> 2) & 3
    if version not in RATES or layer != 1 or bitrate in (0, 15) or rate == 3:
        return 0
    first = version == 3
    kbits = (BITRATES_1 if first else BITRATES_2)[bitrate]
    padding = (header[2] >> 1) & 1
    return (144 if first else 72) * kbits * 1000 // RATES[version][rate] + padding


def may_listen(user, song):
    """Whether ``user`` may play the song's MP3: people who add or edit songs
    (Administrators, Schedulers and Editors), and anyone who sees a lineup it
    is in."""
    from apps.worship import lineups
    from apps.worship.models import LineupItem

    if user.has_perm("songs.add_song") or user.has_perm("songs.change_song"):
        return True
    items = LineupItem.objects.filter(song=song).select_related("lineup__service")
    return any(lineups.visible_to(item.lineup, user) for item in items)
