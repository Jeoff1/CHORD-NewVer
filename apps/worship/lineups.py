"""Lineup rules: building a lineup, reviewing it, and the final say
(Design-Decisions, Phase 6; decisions 0008, 0015 and 0016).

- The lineup comes first; suggestions assist (decision 0015). People add
  songs slot by slot from the pool (or Spotify, through the pool), add one
  suggestion at a time, or fill the empty slots with suggestions. The
  lineup starts, empty, with the first song added. It keeps its own copy
  of each song; later corrections to a run never change it (F4).
- Review: swap a song for a ranked alternative, lock a song in place,
  reorder, remove, add a song from the pool, and regenerate around locked
  songs. A lineup never holds two songs with the same title.
- The Scheduler and the Editor (decision 0019) both build lineups
  (``change_lineup``) and confirm them with the final say
  (``finalize_lineup``); the rules check only the permissions, never a
  role name. The Pastor's Lock and Send back are retired: everyone who may
  change a lineup also has the final say.
- An edit to a confirmed lineup keeps it confirmed and marks it with the
  time: "Edited by <name> (<their label tags>)", such as "Edited by Ana
  Cruz (Pastor)". Only the latest mark shows. Locking or unlocking a song
  isn't an edit.
- Reopening makes the lineup a draft again and lifts the mark.
- **Who sees a confirmed lineup:** holders of ``view_all_lineups``
  (Schedulers and Editors) see every one; other holders of ``view_lineup``
  (Viewers) see only those of services they are assigned to, Pending or
  Accepted. A church with Teams switched off assigns nobody, so there
  Viewers see every confirmed lineup.
- Any pool song can be added except one a person marked "Not a worship
  song"; a song that failed the Worship Check or was never checked gets a
  warning in the review instead (the person's choice wins over the model).
- A cancelled or past service gets no new lineup (F7).
- Review follows what became of each suggestion (kept, picked, swapped,
  removed); confirming records it as Suggestion Feedback (``feedback.py``).

Every function raises ``LineupRefused`` with a message for people when the
action isn't allowed. Views record the audit trail.
"""

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.tags import label_tags
from apps.church.modules import is_enabled
from apps.core.people import display_name
from apps.songs.cleanup import base_title
from apps.songs.models import Song

from . import feedback, sequencing, signals, suggesting
from .models import Lineup, LineupItem, SearchRun, WorshipService

VIEW = "worship.view_lineup"
VIEW_ALL = "worship.view_all_lineups"
CHANGE = "worship.change_lineup"
FINAL_SAY = "worship.finalize_lineup"
SERVING = ("pending", "accepted")
# Holders of any of these plan or run services, so they see every one.
SEES_EVERY_SERVICE = (
    VIEW_ALL,
    CHANGE,
    FINAL_SAY,
    "worship.add_worshipservice",
    "worship.change_worshipservice",
    "worship.change_theme",
    "worship.record_attendance",
    "worship.suggest_songs",
    "teams.add_assignment",
)
ADDED_FROM_POOL = "Added from the song pool."


class LineupRefused(Exception):
    """The action isn't allowed; the message says why."""


def _labels(church):
    return church.label_set


def _check_same_church(lineup, song):
    """A lineup holds only songs of its own church's pool (decision 0014)."""
    if song.church_id != lineup.service.church_id:
        raise LineupRefused("That song isn't in this church's song library.")


# --- Who may do what ---------------------------------------------------------


def has_final_say(user):
    return user.has_perm(FINAL_SAY)


def sees_drafts(user):
    """People who plan lineups see them before they are confirmed."""
    return user.has_perm(CHANGE) or has_final_say(user)


def serves_at(user, service):
    """Whether ``user`` is assigned to ``service`` (Pending or Accepted).
    With Teams switched off nobody is assigned, so every holder of
    ``view_lineup`` counts (decision 0016)."""
    if not is_enabled("teams", service.church):
        return True
    return service.assignments.filter(person=user, reply__in=SERVING).exists()


def sees_only_own(user, church):
    """Whether ``user`` opens only the services they are assigned to (the
    owner, 3 Dec 2026): anyone who plans nothing. The calendar still shows
    them every service. A Viewer is on the team; a church member with no
    role isn't, so they open none. With Teams switched off nobody is
    assigned, so a Viewer opens every service."""
    if any(user.has_perm(name) for name in SEES_EVERY_SERVICE):
        return False
    return is_enabled("teams", church) if user.has_perm(VIEW) else True


def seen_services(services, user, church):
    """``services`` (a queryset of ``church``'s) without those ``user`` may
    not open."""
    if not sees_only_own(user, church):
        return services
    own = WorshipService.objects.filter(
        assignments__person=user, assignments__reply__in=SERVING
    )
    return services.filter(pk__in=own.values("pk"))


def opens_services(user, church):
    """Whether ``user`` has services to list: a church member with no role
    sees them on the calendar only."""
    return user.has_perm(VIEW) or not sees_only_own(user, church)


def may_open_service(user, service):
    """Whether ``user`` may open ``service``'s page."""
    services = WorshipService.objects.filter(pk=service.pk)
    return seen_services(services, user, service.church).exists()


def sees_service(user, service):
    """Whether ``user`` may see ``service``'s lineup once it is confirmed:
    every service with ``view_all_lineups``, else only those they are
    assigned to (decision 0016)."""
    if not user.has_perm(VIEW):
        return False
    return user.has_perm(VIEW_ALL) or sees_drafts(user) or serves_at(user, service)


def visible_to(lineup, user):
    """Whether ``user`` may see the lineup's songs. The team sees only a
    confirmed lineup (Design-Decisions, Phase 6), and a Viewer only one of a
    service they are assigned to."""
    if sees_drafts(user):
        return True
    return lineup.is_confirmed and sees_service(user, lineup.service)


def may_change(lineup, user):
    """Whether ``user`` may change the lineup's songs now."""
    return user.has_perm(CHANGE)


def may_confirm(lineup, user):
    return not lineup.is_confirmed and has_final_say(user)


def check_change(lineup, user):
    if may_change(lineup, user):
        return
    raise LineupRefused(
        f"You may not change this "
        f"{_labels(lineup.service.church).get('lineup').lower()}."
    )  # pragma: no cover (views check the permission first)


def mark_text(lineup):
    """The mark of a confirmed lineup's latest edit: "Edited by <name>
    (<their label tags>)", or "" with no edit. The tags are the editor's
    in the lineup's church now, such as "Pastor"."""
    if not lineup.edited_at:
        return ""
    who = display_name(lineup.edited_by)
    tags = (
        label_tags(lineup.edited_by, lineup.service.church) if lineup.edited_by else []
    )
    return f"Edited by {who} ({', '.join(tags)})" if tags else f"Edited by {who}"


def _check_final_say(user):
    if not has_final_say(user):
        raise LineupRefused("Only people with the final say can do this.")


def _edited(lineup, user):
    """After a change to the songs. An edit to a confirmed lineup keeps it
    confirmed and replaces its mark with this one. Edits to a draft leave
    no mark (and, since the team can't see a draft, notify nobody)."""
    confirmed = lineup.is_confirmed
    if confirmed:
        lineup.edited_at, lineup.edited_by = timezone.now(), user
    lineup.save()
    if confirmed:
        signals.lineup_changed.send(
            sender=Lineup, lineup=lineup, user=user, event=signals.EDITED
        )


def _clear_mark(lineup):
    lineup.edited_at, lineup.edited_by = None, None


# --- The Worship Check, in the review ----------------------------------------


def marked_not_worship(song):
    """A person marked the song "Not a worship song": it can't be added."""
    return song.is_reviewed and song.worship_check == Song.WorshipCheck.REJECTED


def check_warning(song):
    """The warning a song shows in the review when it hasn't passed the
    Worship Check, or "" when it has. A person's choice wins over the
    model, so these songs may still be added."""
    if song.worship_check == Song.WorshipCheck.ACCEPTED:
        return ""
    if marked_not_worship(song):
        return "Marked as not a worship song."
    if song.worship_check == Song.WorshipCheck.REJECTED:
        return "Didn't pass the worship check."
    return "Not checked as a worship song yet."


def _locked_lineup(lineup):
    """The lineup's row, locked for this transaction, so two people's
    changes never interleave."""
    return Lineup.objects.select_for_update().get(pk=lineup.pk)


# --- Suggestions the lineup draws on ------------------------------------------


def source_run(service):
    """The service's latest finished Search Run, or None."""
    return (
        service.search_runs.filter(status=SearchRun.Status.DONE)
        .order_by("-created_at", "-pk")
        .first()
    )


def _reasons(suggestion):
    """The theme reasons a lineup song keeps: why it fits the theme (match,
    tags, other versions). The suggestion's slot reason is left out: it was
    about the slot in the run, and a lineup works out the reason for the
    slot the song is in now (``LineupItem.slot_reason``)."""
    return list(suggestion.reasons)


def _ranked(run):
    """The run's suggestions that still pass the Worship Check, best first."""
    placed, others = suggesting.results(run)
    return sorted([*placed, *others], key=lambda s: s.rank)


def _items(lineup):
    return list(lineup.items.select_related("song", "slot").order_by("position", "pk"))


def _titles(items, exclude=None):
    return {base_title(item.song.title) for item in items if item != exclude}


def alternatives(lineup, item=None):
    """Ranked suggestions that could take ``item``'s place: not already in
    the lineup, and not sharing a title with another of its songs."""
    run = source_run(lineup.service)
    if run is None:
        return []
    items = _items(lineup)
    taken = _titles(items, exclude=item)
    in_lineup = {i.song_id for i in items}
    return [
        s
        for s in _ranked(run)
        if s.song_id not in in_lineup and base_title(s.song.title) not in taken
    ]


def addable_songs(service, lineup=None, query=""):
    """Songs from the pool that could be added: not marked "Not a worship
    song" by a person, not in the lineup, and not sharing a title with one
    of its songs. ``lineup`` is None before the lineup starts."""
    taken = _titles(_items(lineup)) if lineup else set()
    songs = Song.objects.for_church(service.church).exclude(
        worship_check=Song.WorshipCheck.REJECTED, reviewed_at__isnull=False
    )
    if lineup:
        songs = songs.exclude(lineup_items__lineup=lineup)
    if query:
        songs = songs.filter(Q(title__icontains=query) | Q(artist__icontains=query))
    return [song for song in songs if base_title(song.title) not in taken]


def open_slots(lineup, service=None):
    """The template's slots no song in the lineup fills (all of them before
    the lineup starts: pass no lineup and the ``service``)."""
    service = service or lineup.service
    if lineup is None:
        return list(service.template.slots.all())
    filled = {item.slot_id for item in lineup.items.all() if item.slot_id}
    return [s for s in service.template.slots.all() if s.pk not in filled]


# --- Making a lineup ----------------------------------------------------------


def start(service, user):
    """``(lineup, started)``: the service's lineup, started empty when it has
    none (decision 0015), since it starts with the first song a person adds.
    Refused for a cancelled or past service (F7). If two people start it at
    once, the second gets the one the first started."""
    existing = Lineup.objects.filter(service=service).first()
    if existing is not None:
        return existing, False
    closed = suggesting.planning_closed(service)
    if closed:
        raise LineupRefused(closed)
    if not user.has_perm("worship.add_lineup"):
        raise LineupRefused(
            f"You may not start the {_labels(service.church).get('lineup').lower()}."
        )
    try:
        with transaction.atomic():
            return Lineup.objects.create(service=service, run=source_run(service)), True
    except IntegrityError:
        return Lineup.objects.get(service=service), False


def create_from_run(service, user, run=None):
    """Make the service's lineup from a run's placed suggestions, in slot
    order. Refused for a cancelled or past service (F7), when the service
    already has a lineup, or when no run placed any song."""
    closed = suggesting.planning_closed(service)
    if closed:
        raise LineupRefused(closed)
    labels = _labels(service.church)
    lineup_word = labels.get("lineup").lower()
    if Lineup.objects.filter(service=service).exists():
        raise LineupRefused(
            f"This {labels.get('worship_service').lower()} already has a {lineup_word}."
        )
    run = run or source_run(service)
    placed = suggesting.results(run)[0] if run else []
    if not placed:
        raise LineupRefused(
            f"There are no suggested songs to make the {lineup_word} from yet."
        )
    with transaction.atomic():
        lineup = Lineup.objects.create(service=service, run=run)
        LineupItem.objects.bulk_create(
            LineupItem(
                lineup=lineup,
                song=suggestion.song,
                slot=suggestion.slot,
                position=position,
                reasons=_reasons(suggestion),
            )
            for position, suggestion in enumerate(placed)
        )
        feedback.placed(lineup, placed)
        lineup.save(update_fields=["suggestion_outcomes"])
    return lineup


# --- Review actions -----------------------------------------------------------


def _renumber(items):
    for position, item in enumerate(items):
        if item.position != position:
            item.position = position
            item.save(update_fields=["position"])


def _check_unlocked(item, verb):
    if item.locked:
        raise LineupRefused(f"{item.song.title} is locked; unlock it to {verb} it.")


def _check_title(items, song, exclude=None):
    if base_title(song.title) in _titles(items, exclude=exclude):
        raise LineupRefused(
            f"A song called {song.title} is already in the "
            f"{_labels(song.church).get('lineup').lower()}."
        )


def swap(lineup, item, song, user):
    """Put a ranked alternative in place of ``item``'s song. The slot and
    position stay; the key and notes, which were about the old song, go."""
    _check_same_church(lineup, song)
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        _check_unlocked(item, "swap")
        choice = next((s for s in alternatives(lineup, item) if s.song == song), None)
        if choice is None:
            raise LineupRefused(f"{song.title} isn't one of the ranked choices.")
        feedback.turned_down(lineup, item.song_id, feedback.SWAPPED)
        feedback.placed(lineup, [choice], feedback.SWAPPED_IN)
        item.song = song
        item.reasons = _reasons(choice)
        item.key, item.notes = "", ""
        item.save()
        _edited(lineup, user)
    return item


def set_locked(lineup, item, locked, user):
    """Lock a song in place, or unlock it. Not an edit to the songs, so it
    doesn't mark the lineup."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        item.locked = locked
        item.save(update_fields=["locked"])
    return item


def move(lineup, item, step, user):
    """Move ``item`` one place up (``step`` -1) or down (+1). The two songs
    trade places and slots, so the slots stay in the service's order."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        items = _items(lineup)
        index = next(i for i, other in enumerate(items) if other.pk == item.pk)
        target = index + step
        if not 0 <= target < len(items):
            raise LineupRefused(f"{item.song.title} can't move further that way.")
        other = items[target]
        _check_unlocked(items[index], "move")
        if other.locked:
            raise LineupRefused(
                f"{item.song.title} can't move into a locked song's place."
            )
        mine, theirs = items[index], other
        mine.slot, theirs.slot = theirs.slot, mine.slot
        mine.position, theirs.position = theirs.position, mine.position
        mine.save(update_fields=["slot", "position"])
        theirs.save(update_fields=["slot", "position"])
        _edited(lineup, user)


def key_history(item, limit=8):
    """``[(key, service)]``: the service keys ``item``'s song had in the
    confirmed lineups of earlier services (not cancelled), most recent
    first. Shown when choosing the song's key (Design-Decisions, Phase 7)."""
    earlier = (
        LineupItem.objects.filter(
            song_id=item.song_id,
            lineup__status=Lineup.Status.CONFIRMED,
            lineup__service__is_cancelled=False,
            lineup__service__starts_at__lt=item.lineup.service.starts_at,
        )
        .exclude(key="")
        .select_related("lineup__service")
        .order_by("-lineup__service__starts_at")
    )
    return [(other.key, other.lineup.service) for other in earlier[:limit]]


def allowed_moves(items):
    """``{item pk: (up, down)}``: whether each song in ``items`` (in order)
    may move up or down. ``move`` refuses the same moves: past either end,
    a locked song, or into a locked song's place."""
    moves = {}
    for index, item in enumerate(items):
        before = items[index - 1] if index > 0 else None
        after = items[index + 1] if index + 1 < len(items) else None
        free = not item.locked
        moves[item.pk] = (
            free and before is not None and not before.locked,
            free and after is not None and not after.locked,
        )
    return moves


def remove(lineup, item, user):
    """Take a song out; its slot is left empty."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        _check_unlocked(item, "remove")
        feedback.turned_down(lineup, item.song_id, feedback.REMOVED)
        item.delete()
        _renumber(_items(lineup))
        _edited(lineup, user)


def add_from_pool(lineup, song, slot, user, *, suggestion=None):
    """Add a pool song into an empty slot of the service's template or,
    with no slot, at the end. Any song may be added except one a person
    marked "Not a worship song"; one that failed the Worship Check or was
    never checked shows a warning in the review (``check_warning``).
    ``suggestion``: the suggestion the person picked it from, whose reasons
    the song keeps and which is followed as **picked** (decision 0015)."""
    _check_same_church(lineup, song)
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        if marked_not_worship(song):
            raise LineupRefused(
                f"{song.title} was marked as not a worship song, so it can't be added."
            )
        items = _items(lineup)
        if any(i.song_id == song.pk for i in items):
            raise LineupRefused(f"{song.title} is already in it.")
        _check_title(items, song)
        if slot is not None and slot not in open_slots(lineup):
            raise LineupRefused(f"The {slot.name} slot already has a song.")
        item = LineupItem(
            lineup=lineup,
            song=song,
            slot=slot,
            reasons=_reasons(suggestion) if suggestion else [ADDED_FROM_POOL],
        )
        if suggestion is not None:
            feedback.placed(lineup, [suggestion], feedback.PICKED)
        # Before the first song whose slot comes later in the service.
        index = len(items)
        if slot is not None:
            index = next(
                (
                    i
                    for i, other in enumerate(items)
                    if other.slot is None or other.slot.position > slot.position
                ),
                len(items),
            )
        item.position = index
        item.save()
        _renumber([*items[:index], item, *items[index:]])
        _edited(lineup, user)
    return item


def add_suggestion(lineup, suggestion, user):
    """Add one suggested song, picked by a person (decision 0015): into its
    own slot when that is empty, otherwise the first empty slot, otherwise
    at the end."""
    if suggestion.run.service_id != lineup.service_id:
        raise LineupRefused("That suggestion is for another service.")
    empty = open_slots(lineup)
    slot = next((s for s in empty if s.pk == suggestion.slot_id), None)
    if slot is None and empty:
        slot = empty[0]
    return add_from_pool(lineup, suggestion.song, slot, user, suggestion=suggestion)


def fill_from_suggestions(lineup, user):
    """``(lineup, added)``: fill the lineup's empty slots from the service's
    latest suggestions, keeping every song already in it (decision 0015)."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        run = source_run(lineup.service)
        if run is None:
            raise LineupRefused("Find songs first: there are no suggestions yet.")
        slots = open_slots(lineup)
        if not slots:
            raise LineupRefused("Every slot already has a song.")
        kept = _items(lineup)
        kept_titles, kept_songs = _titles(kept), {item.song_id for item in kept}
        candidates = [
            s
            for s in _ranked(run)
            if s.song_id not in kept_songs
            and base_title(s.song.title) not in kept_titles
        ]
        placements = sequencing.place(
            candidates, slots, feel_weight=suggesting.feel_weight(run)
        )
        feedback.placed(lineup, [candidates[p.index] for p in placements])
        new = [
            LineupItem.objects.create(
                lineup=lineup,
                song=candidates[p.index].song,
                slot=p.slot,
                position=len(kept) + n,
                reasons=_reasons(candidates[p.index]),
            )
            for n, p in enumerate(placements)
        ]
        _renumber(_in_service_order([*kept, *new]))
        lineup.run = lineup.run or run
        _edited(lineup, user)
    return lineup, len(new)


def _in_service_order(items):
    """Songs with a slot in the slots' order, then songs without one; songs
    of equal standing keep their order."""
    return sorted(
        items,
        key=lambda i: (i.slot is None, i.slot.position if i.slot else 0, i.position),
    )


def set_details(lineup, item, key, notes, user):
    """The song's service key and notes."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        item.key, item.notes = key, notes
        item.save(update_fields=["key", "notes"])
        _edited(lineup, user)
    return item


def regenerate(lineup, user):
    """Fill the lineup again from the service's latest suggestions, keeping
    every locked song where it is."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        check_change(lineup, user)
        run = source_run(lineup.service)
        if run is None:
            raise LineupRefused("Find songs first: there are no suggestions yet.")
        kept = [item for item in _items(lineup) if item.locked]
        kept_titles = _titles(kept)
        kept_songs = {item.song_id for item in kept}
        filled = {item.slot_id for item in kept if item.slot_id}
        slots = [
            slot
            for slot in lineup.service.template.slots.all()
            if slot.pk not in filled
        ]
        candidates = [
            s
            for s in _ranked(run)
            if s.song_id not in kept_songs
            and base_title(s.song.title) not in kept_titles
        ]
        placements = sequencing.place(
            candidates, slots, feel_weight=suggesting.feel_weight(run)
        )
        replaced = lineup.items.filter(locked=False)
        feedback.forget(lineup, [item.song_id for item in replaced])
        replaced.delete()
        feedback.placed(lineup, [candidates[p.index] for p in placements])
        new = [
            LineupItem.objects.create(
                lineup=lineup,
                song=candidates[p.index].song,
                slot=p.slot,
                reasons=_reasons(candidates[p.index]),
            )
            for p in placements
        ]
        order = sorted(
            [*kept, *new],
            key=lambda i: (
                i.slot is None,
                i.slot.position if i.slot else 0,
                i.position,
            ),
        )
        _renumber(order)
        lineup.run = run
        _edited(lineup, user)
    return lineup


# --- Confirmation and the final say ---------------------------------------------


def confirm(lineup, user):
    """Confirm the lineup, with the final say."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        lineup_word = _labels(lineup.service.church).get("lineup").lower()
        if lineup.is_confirmed:
            raise LineupRefused(f"This {lineup_word} is already confirmed.")
        if not may_confirm(lineup, user):
            raise LineupRefused(f"You may not confirm this {lineup_word}.")
        if lineup.service.is_cancelled:
            raise LineupRefused(suggesting.planning_closed(lineup.service))
        if not lineup.items.exists():
            raise LineupRefused(f"Add a song before confirming the {lineup_word}.")
        lineup.status = Lineup.Status.CONFIRMED
        lineup.confirmed_at, lineup.confirmed_by = timezone.now(), user
        lineup.save()
        feedback.record(lineup)
        signals.lineup_changed.send(
            sender=Lineup, lineup=lineup, user=user, event=signals.CONFIRMED
        )
    return lineup


def _back_to_draft(lineup):
    lineup.status = Lineup.Status.DRAFT
    _clear_mark(lineup)


def reopen(lineup, user):
    """Make a confirmed lineup a draft again. The team then sees a note
    that it is being revised."""
    with transaction.atomic():
        lineup = _locked_lineup(lineup)
        _check_final_say(user)
        if not lineup.is_confirmed:
            raise LineupRefused(
                f"This {_labels(lineup.service.church).get('lineup').lower()} "
                "isn't confirmed."
            )
        _back_to_draft(lineup)
        lineup.save()
    return lineup


# --- The audit trail ------------------------------------------------------------


def _songs(lineup):
    return "; ".join(
        f"{item.position + 1}. "
        + (f"{item.slot.name}: " if item.slot else "")
        + f"{item.song.title}, {item.song.artist}"
        + (f", key {item.key}" if item.key else "")
        + (", locked" if item.locked else "")
        for item in _items(lineup)
    )


LINEUP_AUDIT_FIELDS = {
    "Status": lambda lineup: lineup.get_status_display(),
    "Songs": _songs,
    "Song notes": lambda lineup: "; ".join(
        f"{item.song.title}: {item.notes}" for item in _items(lineup) if item.notes
    ),
}
