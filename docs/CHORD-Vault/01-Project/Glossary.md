# CHORD (new version)

A worship planning system usable by any Christian church. Churches
configure what they do; the system never asks what denomination they are.

## Language

### The church and its configuration

**Church Profile**:
The record describing one church on the platform: its name, slug, contact
details, About, enabled Modules and Labels. One installation holds many
([[0014-church-platform]]).
_Avoid_: tenant, organization

**Church Official**:
Someone a church shows on its public page, as a name and a position in its
own words. Not an account, Ministry or System Role, and gives no access
([[0022-church-officials-are-display-only]]).
_Avoid_: leader, staff

**Church Platform**:
One CHORD installation serving many churches, each with its own data,
roles and settings.
_Avoid_: multi-tenant, SaaS

**Membership**:
A user's place in one church: which church, their System Role there (one or
none), their Tags, and whether it is active. A user has at most one
Membership per church and may belong to several churches. Everyone with an
active Membership is a Church Member.
_Avoid_: tenant user, seat

**Current Church**:
The church a signed-in person is working in right now, chosen in the
Church Menu and kept for their session. Permissions and every staff
page follow it.
_Avoid_: active tenant, workspace

**Church Menu**:
The dropdown on the sidebar's church panel (since 2026-12-01): the
person's churches to switch between, the church's page (Edit church page
for the people who manage it, View church page for others), and Add
church for its administrators, which opens the registration wizard and
makes a separate church.
_Avoid_: church switcher (the account menu's old list), workspace picker

**Form Pop-up**:
An Add or Edit form shown in a modal over the page it was opened from
(since 2026-12-02): the form of its own page, posted to that page, which
still checks it; the page still opens on its own without JavaScript.
_Avoid_: dialog form, inline form

**Church Homepage**:
A church's public page (`/churches/<slug>/`): what the church chose to
publish, and Occasion Types anyone signed in may request.
_Avoid_: profile page, landing page

**Church CMS**:
Editing the Church Homepage from the page itself (cover, logo, Edit
profile, View as visitor), open only to the people who manage the church.
_Avoid_: page builder, site editor

**Directory**:
The public list of churches that chose to appear in it (`/churches/`).
_Avoid_: marketplace

**Module**:
A feature area (Members, Worship, Teams, Announcements) that ships in every
installation and that the church switches on or off. A Module can need
another: Teams counts as off while Worship is off.
_Avoid_: plugin, add-on

**Label**:
The church's own word for a common concept, such as "Sermon", "Homily" or
"Message" for the talk given at a service.
_Avoid_: terminology preset

**System Role**:
One of five fixed jobs: Administrator, Scheduler and Editor, Scheduler,
Editor, Viewer. The Scheduler and the Editor don't include
each other ([[0019-scheduler-and-editor-jobs]]). A person holds one or none in each church; churches can't add,
rename or delete them or change their permissions
([[0016-system-roles-and-tags]]). "Role" alone means this. Who a person is
in the church is their Tags, not their role.
_Avoid_: user type, position, custom role

**Temporary Admin Access** ("Admin access" on screen):
Most of the Administrator's access, lent by an Administrator to one Editor (or
Scheduler and Editor) until an Administrator turns it off. It isn't a System
Role: the person keeps their own ([[0020-temporary-admin-access]]).
_Avoid_: acting admin, stand-in (the test doubles and the keyword engine)

**Ministry** (`Tag` in the code):
A label a church gives its people, such as Pastor, Worship Leader, Vocals
or Guitar, from a Church-edited List (Members > Ministries). A person can
have many; ministries give no access. They were called Tags until the owner
chose this word on 2 Dec 2026; only a label, with no module for managing
ministries. A **Praise Team ministry** is a voice or instrument:
only people on the Team with it can be assigned to it. Labels such as
Pastor are given only by an Administrator. Not the same as a Theme Tag,
which belongs to songs and themes.
_Avoid_: tag (on screen), team part, label (alone; that is a Label), badge

**Audit Trail**:
The permanent record of who changed what, and when. Entries are never
edited or removed. From Phase 9A it also records sign-ins, sign-outs and
failed sign-ins (as Sign-in Events, kept apart from changes); a user's
**History** is their part of it.
_Avoid_: history, log (alone)

**Church-edited List**:
A short list a church defines for itself, such as Membership Statuses,
Series or Theme Tags. Entries are switched off rather than deleted.
_Avoid_: lookup table, dropdown values

**Denomination**:
A church's religious body. CHORD never records or uses it; see
[[0001-configure-behavior-not-identity]].
_Avoid_: Tradition, religion

### People

**Member**:
A person in the church's directory, whatever their Membership Status. A
visitor also has a Member record. Churches may rename it with the "member"
Label.
_Avoid_: contact, person record, parishioner (that's one church's Label)

**Membership Status**:
The church-edited state of a Member, such as Member, Visitor or Moved Away.
Some statuses count as active.
_Avoid_: member type, category

**Household**:
Members who live together, such as a family. Each person in it can have a
Household Role.
_Avoid_: family (not every household is a family)

**Household Role**:
A person's church-edited place in a Household, such as Head, Spouse or
Child.
_Avoid_: relationship type (the code's model name)

**Custom Field**:
A field the church adds to a kind of record, such as "Baptism date" on
every Member. It can be required, and private.
_Avoid_: extra field, user-defined field

**Church Member**:
Everyone with an active Membership in a church, with or without a System
Role; it isn't a role and nobody assigns it (since
[[0016-system-roles-and-tags]]). A church member sees the schedule,
announcements and their own account, and requests Occasions, but never
lineups or song pages. Not the same as a Member record: a Member is a
directory entry, with or without an account.
_Avoid_: member user, congregant

**Age Group**:
A church-edited age range, such as Youth or Senior Citizens, worked out from
a Member's birth date for reports (Phase 9A).
_Avoid_: age bracket, category

**Temporary Password**:
The password an account starts with when an administrator makes it, in a
batch (random, emailed to the person) or in Add user, or sets it for
someone else. Never stored in plain text or logged. At first sign-in the
person confirms their email with a code, then changes it (Phase 9A; 29 Nov
2026).
_Avoid_: default password

**Email Code**:
A 6-digit code emailed to prove an address is the person's: when a visitor
makes an account while requesting a booking, and at the first sign-in with
a Temporary Password. It lasts 10 minutes and works once.
_Avoid_: OTP, PIN

**Archive**:
To take a record out of everyday lists without deleting it. Archiving can
be undone.
_Avoid_: delete, remove

### Worship planning

**Worship Service**:
One gathering for worship on one date. Churches may rename it with the
"worship service" Label (Mass, Service, Gathering). The
[[Concept-Brief]] calls it a service.
_Avoid_: event, service (alone, in code and notes)

**Service Template**:
A kind of Worship Service the church holds, such as its main weekly
service or a youth night, with its Song Slots and an optional usual day
and time.
_Avoid_: service type, event type

**Occasion**:
A special service that is not a Worship Service, such as a wedding, a
baptism or a funeral, of one Occasion Type. It records who it is for, the
officiant and the venue, and books time on the calendar; it has no theme,
lineup or team ([[0013-occasions-module]]; Phase 9A).
_Avoid_: requested service, sacrament, rite, event

**Occasion Type**:
A church-edited kind of Occasion, such as Wedding, with how long it usually
takes.
_Avoid_: occasion template, service type

**Occasion Request**:
A signed-in person's request for an Occasion on a date and time: Pending,
then Approved (which books the Occasion) or Declined, or withdrawn while
Pending. Approving is the permission `occasions.approve_occasion`.
_Avoid_: service request (on screen it is a "booking request")

**Booking (on screen)**:
The word the screens use for an Occasion (the owner, 29 Nov 2026): an
Occasion is a "booking", an Occasion Type a "booking type" and an
Occasion Request a "booking request"; the Module is called Bookings. On
screen "service" means only a Worship Service, except the church page's
"Available services" heading. The code, routes and data keep the name
Occasion.

**Booked Time**:
The time a Worship Service takes, from its start for its template's length
(or an Occasion, for its own length). Nothing may overlap a booked time:
a worship service, an occasion or a request whose time overlaps another
booking that isn't cancelled is refused (worship services too since
2026-12-01); back-to-back is fine. People who don't plan see only
"Booked".
_Avoid_: reservation, slot (a Song Slot is something else)

**Song Slot**:
A place in a Service Template where a song is sung, in order, such as
Opening or Response, with the Feel that suits it.
_Avoid_: position, segment

**Feel**:
How a song moves: upbeat, mid-tempo or slow. The system guesses it from
the lyrics, leaves it unset when it isn't sure, and a person corrects it.
Song Slots prefer songs of their feel but don't require them.
_Avoid_: tempo, energy (Spotify no longer gives either)

**Theme**:
What a Worship Service's message is about: a title, a main scripture
(with its passage's text from the theme's Bible when it names a
passage), notes and, optionally, the **Sermon PDF** (the sermon the pastor will
preach from; named with the "sermon" Label). Song suggestions start from
all of it, read in passages when it is long.
_Avoid_: topic, sermon (the sermon is the talk; the Theme describes it)

**Bible**:
A Bible the Main scripture is read from: the World English Bible, the
**default** that comes with CHORD, or a church's **own**, uploaded by its
Administrator. Each is on or off ([[0021-church-bibles]]). `Edition` in the
code.
_Avoid_: version, translation (a church may have two of the same)

**Schedule report**:
One of four reports on the Reports page about the schedule: the worship service
schedule, what is coming up, the team's schedule, and each service's readiness.
A service is **ready** when it has a theme, a team (with Teams on), songs and a
confirmed lineup.
_Avoid_: event report (CHORD has no events)

**Deuterocanonical books**:
The books in some churches' Bibles and not others' (Tobit, Judith,
Wisdom of Solomon, Sirach, Baruch, the Maccabees and others). Offered for
the Main scripture only when the church's Bible settings include them.
_Avoid_: Apocrypha (a judgement some churches don't share), Catholic books

**Series**:
A church-edited group of Worship Services whose Themes belong together.
Shown with the "sermon" Label, as in "Sermon series".
_Avoid_: campaign, season (a season is a time of year)

**Song Pool**:
Every song the system has checked, with its lyrics and analysis. It grows
from Spotify with each Theme, and people may add a song that isn't on
Spotify by hand (decision 0017).
_Avoid_: song database, catalogue

**Church Recording**:
The MP3 a church uploads of a Song that isn't on Spotify (decision 0018),
private to the people who may listen. On screen it is "MP3".
_Avoid_: track, practice track

**Song**:
One track in the Song Pool: what Spotify says it is (or what a person typed,
when it isn't on Spotify), its lyrics from
LRCLIB, its Worship Check, Theme Tags, Feel, and whether the team knows
it.
_Avoid_: track (Spotify's word for the recording)

**Version**:
One of several Songs in the pool that are the same song: covers and live
recordings, found by alike lyrics and titles. Suggestions show one version
of each song; the pool keeps them all.
_Avoid_: duplicate, cover (alone)

**Worship Check**:
Whether a Song reads as a Christian worship song: Not checked, Worship
song, or Not a worship song. The church's rules decide it from the
Worship Score and the Pass Mark; a person can correct it. Only worship
songs are suggested.
_Avoid_: filter, classification

**Pass Mark**:
The Worship Score a Song needs to pass the Worship Check: a church
setting, 0.5 unless the church changes it. With the church's optional
rule, artists not on the Trusted Artists list need a stricter mark or a
person's review.
_Avoid_: threshold (in UI text), cut-off

**Worship Check Settings**:
The church's one set of Worship Check rules: the Pass Mark and the rule
for artists not on the Trusted Artists list. They apply after the model;
the artist name never reaches it.
_Avoid_: classifier settings

**Model's Worship Score**:
How strongly a Song's lyrics read as worship, from the ML model and the
lyrics alone (`worship_model_score`). Anything model-related, such as
training, uses this score.
_Avoid_: raw score (in UI text), confidence

**Worship Score**:
The Model's Worship Score plus the Trusted Artist bonus, if the Song's
artist is a Trusted Artist. The Worship Check uses it; training never does.
_Avoid_: adjusted score (in UI text)

**Theme Tag**:
A worship theme a Song can be about, such as Grace or Hope, from a
church-edited list. The analysis suggests up to four per Song.
_Avoid_: category, topic, genre (a genre is Spotify's)

**Trusted Artist**:
An artist on the church's list whose Songs pass the Worship Check more
easily: a bonus added to the Worship Score by a church rule after the
model runs. The artist name never reaches the model. The list starts empty.
_Avoid_: approved artist, whitelist

**Reviewed**:
A Song whose Worship Check, Theme Tags or Feel a person has saved. Later
analysis keeps those and renews only the scores.
_Avoid_: verified, approved

**Lineup**:
The songs chosen for a Worship Service, in order. Churches may rename it
with the "lineup" Label (Set List, Song List). A Lineup is a draft or
confirmed; the team sees it only once it is confirmed.
_Avoid_: setlist, worship plan, playlist (a playlist is on Spotify)

**Planning Steps**:
The steps of planning one Worship Service, shown to people who plan:
Theme, the church's team (the "team" Label, default "Praise Team"; only
while Teams is on), Song Lineup and Confirm. The **next-step panel** on
the service page names the first step not done and gives one button for
it. The **rundown** is the Confirm step's page: what will be confirmed,
with warnings.
_Avoid_: wizard, workflow (alone), checklist

**Service Key**:
The key a Lineup's song is sung in at that Worship Service, kept on the
song's place in the Lineup. Chord sheets keep only the song's original key
and are transposed to the Service Key when shown. When choosing it, the
keys the song was sung in before (from confirmed Lineups, most recent first)
are shown.
_Avoid_: song key (that is the original key)

**Suggestion Feedback**:
What people did with each Suggestion placed in a Lineup, recorded when the
Lineup is confirmed: **kept** (a top pick that stayed), **swapped in** (an
alternative the leader chose in a swap), **picked** (a suggestion a person
added on its own; decision 0015), **swapped** (replaced by a swap) or
**removed**. Songs replaced by regenerating, and songs added from the pool,
leave none; confirming again replaces it. The training data for learning to
rank, holding only lyrics-based scores and the church's own data, never
Spotify data.
_Avoid_: rating, review (a song is Reviewed in the Song Pool)

**Song Usage**:
Which Songs were in the confirmed Lineups of Worship Services (not
cancelled), and when. Computed when needed, never stored. Ranking counts
every confirmed Lineup of an earlier Worship Service, as familiarity and
recent use; the song usage report counts only Worship Services already
held. A song sung again sooner than the repeat window has a note in the
report.
_Avoid_: play count, plays (nothing is counted from Spotify)

**Chord Sheet**:
A song's chords and words in ChordPro, in the song's original key. It is
transposed on the server for each view: the Service Key, a personal
transpose, a capo or Nashville numbers. A pasted chart is converted to
ChordPro on the server; a Scheduler's paste is approved at once (a paste by
someone who may add but not approve waits for approval). A Song
has at most one approved Chord Sheet.
_Avoid_: chart (alone), tab

**Chart Mark**:
Something in a Chord Sheet's brackets that isn't a plain chord. An optional
chord in parentheses, such as (F#m7), transposes and keeps its parentheses.
N.C., repeat marks (x2) and footnote marks (*) stay as written. Anything
else that can't be read is kept as written, a ChordPro annotation
([*text]): shown in grey italic and never transposed.
_Avoid_: bad chord, error (a kept mark never stops a save)

**Rhythm Line**:
A line of bars and beats, such as |D//G|////| or Worship Together's
[| D / / G | / / / / |]. Each chord in it gets its own bracket, so it
transposes; one that can't be read becomes a comment.
_Avoid_: intro line, strum pattern

**Personal Transpose**:
A musician's own view of a Chord Sheet: another key, a capo or Nashville
Numbers. It lives only in the page address and is never saved; the Service
Key stays the same for everyone.
_Avoid_: my key, saved key

**Nashville Numbers**:
Chords written as numbers counted from the key's tonic: in G, Em7 is 6m7
and D/F# is 5/7. In a minor key, 1 is the minor tonic (A minor's Am is 1m).
A capo doesn't change them.
_Avoid_: roman numerals, degrees (in UI text)

**Recording Key**:
The key of the Spotify recording, entered by a person on the Song (Spotify
gives none). The practise-along toggle shows the chords in it, and is
hidden when it isn't set.
_Avoid_: original key (that is the Chord Sheet's), track key

**Spotify Connection**:
A user's own Spotify account, connected from "Spotify account" in their
menu with Spotify's Authorization Code flow. Its tokens are stored
encrypted and are never shown or logged. It plays songs in full in the
browser (with Premium) and holds the Lineup Playlists that user saves.
One per user; it is not the app's own Spotify credentials.
_Avoid_: Spotify login, linked account

**Lineup Playlist**:
The Spotify playlist a confirmed Lineup is saved as, named with the
service name and date. It goes to the Church Spotify Account, as a public
playlist, when one is connected; otherwise to the account of the person who
confirmed or pressed "Save to Spotify", as a private one. Each Lineup has
its own; saving again updates it on the same account. It holds the
Lineup's songs that are on Spotify, in order. See
[[0010-store-own-playlist-id]].
_Avoid_: setlist, service playlist (in UI text, "Spotify playlist")

**Church Spotify Account**:
An optional church setting: one Spotify account the church owns, connected
in church settings (the Spotify tab) by people who may change them. While
connected, every Lineup Playlist is kept on it as a public playlist that
everyone who sees the confirmed Lineup can open. It holds only playlist
scopes and is never used for playback. See [[0011-church-spotify-account]].
_Avoid_: shared account, team account

**Final Say**:
The permission `worship.finalize_lineup`, held by the Scheduler and the
Editor (and the Administrator). Its holders, called "the pastor" in the rules, confirm and
reopen a Lineup. See [[0008-final-say-permission]]. The Pastor's Lock and
Send Back it once gave are retired ([[0016-system-roles-and-tags]]).
_Avoid_: pastor override, veto, pastor's lock

**Locked Song**:
A song in a Lineup kept where it is: it isn't swapped, moved, removed or
regenerated, and no other song moves into its place, until it is unlocked.
Locking or unlocking isn't an edit, so it leaves no Mark.
_Avoid_: pinned, fixed

**Mark**:
The latest edit to a confirmed Lineup, with the time, shown to everyone
who can see it: "Edited by <name> (<their label Tags>)", such as "Edited by
Ana Cruz (Pastor)", or the name alone. Only the latest shows; reopening
clears it.
_Avoid_: badge, edit history (only the latest edit shows)

### Song suggestions

**Search Run**:
One search for a Worship Service's songs, from its Theme to ranked
Suggestions: its progress, what it searched, and what it found.
_Avoid_: job, task, search (alone)

**Suggestion**:
A Song a Search Run ranked for a Worship Service, with its score and the
reasons it was picked. Some are placed in the Song Slots; the rest are
choices for swapping. Suggestions are not a Lineup: team members never
see them.
_Avoid_: recommendation (Spotify's word), pick

**Search Worker**:
The one background process (`manage.py run_worker`) that carries out
Search Runs and fetches and analyses songs between them.
_Avoid_: job queue, Celery, background task

**Season**:
A church-edited time of the year, such as a time of preparation before a
festival, with the Theme Tags that suit it. Songs with those tags rank
higher for Worship Services in it. None are defined at first.
_Avoid_: liturgical season, church year (not every church keeps one)

**Suggestion Settings**:
The church's one set of choices for finding and ranking songs: search
genres, phrases per Theme, pages per phrase, market, the ranking weights,
the repeat window and how many ranked songs a run keeps.
_Avoid_: preferences, configuration

**Spotify Limit**:
A 429 answer from Spotify, kept with its reason and Retry-After. While one
is in force, CHORD doesn't call Spotify. A quota lockout, or a wait over an
hour, **pauses** Spotify: suggestions then rank the Song Pool instead.
_Avoid_: ban, block (alone)

### Teams

**Part**:
The Praise Team tag (a voice or instrument, such as Vocals or Bass) a
person takes in an Assignment. Team Parts became Praise Team tags on
2 Dec 2026 ([[0016-system-roles-and-tags]]).
_Avoid_: position, instrument (alone), ministry role, team part

**Team**:
The people who hold the permission `teams.view_assignment` (the Viewer
level and up). Only they choose Praise Team tags, have Blackout Dates, can
be assigned and can take a Swap Request.
A **service's team** is that service's assigned people whose reply is
Pending or Accepted. The service page and the Planning Steps name it with
the church's "team" Label (default "Praise Team").
_Avoid_: band, musicians, ministry

**Assignment**:
One person taking one Part (a Praise Team tag) at one Worship Service, with
their **Reply**: Pending, Accepted or Declined. Only people on the Team with
the part's Praise Team tag can be assigned, never on a Blackout Date, and never to a
cancelled or past service.
_Avoid_: booking, slot (that is a Song Slot), schedule entry

**Blackout Date**:
A range of whole days, in the church's time zone, on which a person can't
serve. It can't cover a day they already have a Pending or Accepted
Assignment.
_Avoid_: unavailability, time off, leave

**My Schedule**:
A person's own page in Teams: their Assignments with reply buttons, their
Praise Team tags and their Blackout Dates.
_Avoid_: my roster, calendar (that is the service calendar)

**Swap Request**:
A person asking to be replaced in an Assignment (Pending or Accepted, at a
future service that isn't cancelled); they may withdraw it while it is
open. The first person on the Team who has the part, isn't blacked out
that day and isn't already on that service takes it, with no approval, and
gets the Assignment as Accepted; the original Assignment ends.
_Avoid_: substitution, trade

**Notification**:
A note in the app for one person, about a change that concerns them: a
Lineup confirmed or a confirmed one edited, for a service they serve at,
being assigned, or an answer to their Occasion Request. Never sent by
email or SMS. Unread ones are counted in the navigation. Core, not part of
a Module: everyone signed in has them, whichever Modules are on.
_Avoid_: alert, message (alone)

**Announcement**:
A note posted to everyone signed in, or to one Worship Service's assigned
team. Archived by its author; it has no expiry.
_Avoid_: post, bulletin, news
