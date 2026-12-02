---
status: accepted
---

# Songs that aren't on Spotify are added by hand and may play from YouTube

A church may want a song Spotify doesn't have, such as one it wrote. People
who add songs may now type one in, and give it a YouTube link so the team
can play it. Approved by the project owner on 2026-12-02. It replaces the
"Left for later" option of [[0015-lineup-first-suggestions-assist]].

## Considered Options

- **Type the song in, with no playback.** Enough for the lineup, but the
  team can't listen. Kept as the case where no link is given.
- **A YouTube link** (chosen). Nothing is downloaded or stored but the
  video's ID. It needs internet, and some videos can't be played outside
  YouTube; "Open on YouTube" covers those.
- **Upload an audio file.** Not built: it goes against "Never store audio"
  (AGENTS.md), and needs storage and proof of the church's rights. May come
  later for recordings the church made itself.
- **A link to any other site.** Not built: links break or are private, and
  most can't be played on the page.

## Consequences

- A Song may have no Spotify track ID and still be in a lineup. It is left
  out of the Spotify playlist.
- Its lyrics still come only from LRCLIB. When LRCLIB has none, the song
  can't be suggested for a theme, but people can add it themselves.
- A typed title or artist is treated like Spotify's: never model input or a
  training feature. The same holds for the YouTube video.
