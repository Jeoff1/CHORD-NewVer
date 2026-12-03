"""The sidebar of the signed-in pages (dashboard redesign, 27 Nov 2026).

The menu lists only what the person may open: a link shows when its Module
is switched on (``is_enabled``) and the person holds the permission its
page needs; a group or category with nothing left in it disappears. Labels
come from the church (decision 0001).

On screen the Occasions Module is called "Bookings": one group under
Management holds everything about special events (the owner, 29 Nov 2026,
replacing the separate "Services" group of 27 Nov), and since 1 Dec 2026
its only link is All Bookings; its code, routes and data keep the name
Occasions. Detailed configuration stays in the Settings hub.

Someone who only asks for bookings (``is_applicant``) has a shorter menu
(UI/UX owner, 3 Dec 2026): Dashboard, Requests (their own, at every
church) and Announcements. They open the calendar from the dashboard; no
permission changes.
"""

from dataclasses import dataclass, field

from django.urls import reverse

from .modules import is_enabled

# The Occasions Module's permissions (apps/occasions/rules.py), named here
# because Church Setup never imports a Module.
VIEW_BOOKINGS = "occasions.view_occasion"
REQUEST_BOOKING = "occasions.request_occasion"
APPROVE_REQUESTS = "occasions.approve_occasion"
# Any of these opens some worship service (apps/worship/lineups.py): on the
# team, or planning or running services.
OPENS_SERVICES = (
    "worship.view_lineup",
    "worship.add_worshipservice",
    "worship.change_worshipservice",
    "worship.change_theme",
    "worship.record_attendance",
    "worship.suggest_songs",
    "teams.add_assignment",
)
# Held only by the Administrator level and superusers; never lent (0020).
MANAGE_CHURCH = "church.change_churchprofile"

# The sidebar's remembered state, written by sidebar.js and read here so the
# page arrives drawn the way the person left it (no jump on load):
# "icons" or "full", and which categories and groups are open, as
# "planning:1.songs:0.management-bookings:0".
MODE_COOKIE = "chord_sidebar"
OPEN_COOKIE = "chord_sidebar_open"


def is_applicant(user, church):
    """Whether ``user`` is an ordinary church member who only asks for
    bookings: they hold nothing beyond what every member holds. Judged by
    permissions, never a role name (decision 0001). With a Current Church,
    Bookings must be switched on there; someone with none counts too."""
    if church is not None and not is_enabled("occasions", church):
        return False
    return is_ordinary_member(user)


def is_ordinary_member(user):
    """Whether ``user`` holds nothing beyond what every member holds."""
    from apps.accounts.roles import MEMBER_PERMISSIONS

    if not user.is_authenticated or user.is_superuser:
        return False
    return user.get_all_permissions() <= set(MEMBER_PERMISSIONS)


def has_own_requests_link(user, church):
    """Whether someone who manages the church's bookings also gets My
    Requests, for what they ask for themselves (UI/UX owner, 3 Dec 2026):
    the people who manage the church, by permission. Editors, who approve
    without managing the church, don't (28 Nov 2026)."""
    return (
        is_enabled("occasions", church)
        and user.has_perm(REQUEST_BOOKING)
        and user.has_perm(APPROVE_REQUESTS)
        and user.has_perm(MANAGE_CHURCH)
    )


def saved_open(request):
    """{key: is open} from the sidebar's cookie; anything malformed is
    ignored."""
    found = {}
    for part in request.COOKIES.get(OPEN_COOKIE, "").split("."):
        key, _, value = part.partition(":")
        if key and value in ("0", "1") and len(key) <= 60:
            found[key] = value == "1"
    return found


@dataclass
class NavLink:
    label: str
    url: str
    icon: str = ""
    # View names (``namespace:name``) where this link is the current page,
    # and prefixes of them, for pages that belong to it (a service's own page
    # belongs to the schedule). An exact match beats a prefix; a longer
    # prefix beats a shorter one.
    exact: tuple = ()
    prefixes: tuple = ()
    active: bool = False
    # The page's URL name, so the template can add a count (All Bookings
    # shows the waiting requests, from Occasions' context).
    key: str = ""

    def score(self, view_name):
        if view_name in self.exact:
            return 1000
        return max(
            (len(prefix) for prefix in self.prefixes if view_name.startswith(prefix)),
            default=0,
        )


@dataclass
class NavGroup:
    key: str
    label: str
    links: list = field(default_factory=list)
    # As the person left it; None until they open or close it.
    saved: bool | None = None

    @property
    def active(self):
        return any(link.active for link in self.links)

    @property
    def open(self):
        """Open when it holds the current page, else as the person left it;
        a group starts open."""
        return self.active or (True if self.saved is None else self.saved)


@dataclass
class NavCategory:
    key: str
    label: str
    icon: str
    links: list = field(default_factory=list)
    groups: list = field(default_factory=list)
    saved: bool | None = None

    @property
    def open(self):
        """Open when it holds the current page, else as the person left it;
        a category starts closed."""
        return self.active or bool(self.saved)

    @property
    def all_links(self):
        return self.links + [link for group in self.groups for link in group.links]

    @property
    def active(self):
        return any(link.active for link in self.all_links)


def _link(user, permission, label, url_name, **kwargs):
    """A NavLink when the person holds ``permission`` (any one of a tuple),
    else None."""
    permissions = permission if isinstance(permission, tuple) else (permission,)
    if not any(user.has_perm(p) for p in permissions):
        return None
    return NavLink(label=label, url=reverse(url_name), key=url_name, **kwargs)


def _kept(*links):
    return [link for link in links if link is not None]


def build(request, settings_menu=None):
    """The sidebar for ``request``: top links, categories, the Settings link,
    and the current page's label for the header."""
    user = request.user
    church = request.church
    labels = church.label_set
    on = {
        code: is_enabled(code, church)
        for code in ("members", "worship", "teams", "occasions", "announcements")
    }
    settings_url = getattr(settings_menu, "home_url", None) if settings_menu else None
    if isinstance(settings_menu, dict):
        settings_url = settings_menu.get("home_url")

    dashboard = NavLink("Dashboard", reverse("home"), icon="home", exact=("home",))

    applicant = is_applicant(user, church)
    requests = None
    management = NavCategory("management", "Management", "inbox")
    if on["occasions"]:
        # One Bookings group with one link (the owner, 1 Dec 2026): New
        # Booking, Booking Requests, Request a Booking and My Requests are
        # tabs and pop-ups of the Bookings page now, so every Occasions page
        # marks this link as the current one. People who don't see the
        # church's bookings (a Church Member by default) only ask, so theirs
        # is My Requests. The pages and their permissions are as before.
        every_page = (
            "occasions:home",
            "occasions:list",
            "occasions:detail",
            "occasions:update",
            "occasions:create",
            "occasions:requests",
            "occasions:decide",
            "occasions:request",
            "occasions:my_requests",
            "occasions:withdraw",
        )
        bookings = NavGroup(
            "bookings",
            "Bookings",
            _kept(
                _link(
                    user,
                    VIEW_BOOKINGS,
                    "All Bookings",
                    "occasions:list",
                    exact=every_page,
                )
                or _link(
                    user,
                    APPROVE_REQUESTS,
                    "All Bookings",
                    "occasions:requests",
                    exact=every_page,
                )
                or _link(
                    user,
                    REQUEST_BOOKING,
                    "My Requests",
                    "occasions:my_requests",
                    exact=every_page,
                )
            ),
        )
        if applicant:
            # A main link of its own, with their own pending count.
            requests = NavLink(
                "Requests",
                reverse("public_requests:my_requests"),
                icon="inbox",
                exact=(*every_page, "public_requests:my_requests"),
            )
        elif bookings.links:
            if has_own_requests_link(user, church):
                # Their own, at every church, apart from All Bookings.
                bookings.links.append(
                    NavLink(
                        "My Requests",
                        reverse("public_requests:my_requests"),
                        key="public_requests:my_requests",
                        exact=("public_requests:my_requests",),
                    )
                )
            management.groups = [bookings]

    planning = NavCategory("planning", "Planning", "calendar")
    songs = NavCategory("songs", "Songs", "music-note")
    if on["worship"]:
        planning.links = _kept(
            # Not for a church member with no role: they open no services, and
            # see what is scheduled on the Calendar (owner, 3 Dec 2026).
            _link(
                user,
                OPENS_SERVICES,
                labels.get("worship_service", plural=True),
                "worship:home",
                prefixes=("worship:",),
                # Assigning a service's team is a planning step of that
                # service, so it stays under the schedule (owner, 1 Dec 2026).
                exact=("teams:assign",),
            ),
            _link(
                user,
                "worship.view_worshipservice",
                "Calendar",
                "worship:calendar",
                exact=("worship:calendar",),
            ),
            _link(
                user,
                "teams.view_assignment",
                "My Schedule",
                "teams:my_schedule",
                prefixes=("teams:my_", "teams:blackout", "teams:reply", "teams:swap"),
            )
            if on["teams"]
            else None,
            _link(
                user,
                "teams.add_assignment",
                "Team Roster",
                "teams:roster",
                exact=("teams:roster", "teams:person_tags"),
            )
            if on["teams"]
            else None,
            _link(
                user,
                (
                    "worship.view_schedule_report",
                    "worship.view_song_usage",
                    "worship.record_attendance",
                ),
                "Reports",
                "worship:reports",
                prefixes=("worship:report",),
            ),
        )
        songs.links = _kept(
            _link(
                user, "songs.view_song", "Song Pool", "songs:list", prefixes=("songs:",)
            ),
            _link(
                user,
                "songs.add_song",
                "Find Songs",
                "songs:spotify_search",
                exact=("songs:spotify_search", "songs:spotify_add"),
            ),
        )

    members = NavCategory("members", labels.get("member", plural=True), "people")
    members.links = _kept(
        _link(
            user,
            "members.view_member",
            f"{labels.get('member')} Directory",
            "members:list",
            prefixes=("members:",),
        )
        if on["members"]
        else None,
        _link(
            user,
            "members.view_household",
            "Households",
            "members:household_list",
            prefixes=("members:household",),
        )
        if on["members"]
        else None,
        # Accounts, tags and the audit trail are core, so they stay when Members
        # is off. They are pages of their own, not Settings pages (the owner,
        # 28 Nov 2026); System Roles are in Settings (UI/UX owner, 3 Dec 2026).
        _link(
            user,
            "accounts.view_user",
            "Users",
            "accounts:user_list",
            prefixes=("accounts:user",),
        ),
        _link(
            user,
            "accounts.view_tag",
            "Ministries",
            "accounts:tags_list",
            prefixes=("accounts:tags_",),
        ),
        _link(
            user,
            "audit.view_auditevent",
            "Audit Log",
            "audit:log",
            prefixes=("audit:",),
        ),
    )

    announcements = (
        NavLink(
            "Announcements",
            reverse("announcements:list"),
            icon="megaphone",
            prefixes=("announcements:",),
        )
        if on["announcements"]
        else None
    )
    settings = NavLink("Settings", settings_url, icon="gear") if settings_url else None

    categories = [
        category
        for category in (management, planning, songs, members)
        if category.all_links
    ]
    every_link = [dashboard, *[link for c in categories for link in c.all_links]]
    every_link += _kept(requests, announcements)
    if applicant:
        # Not in their menu, but the header still names the schedule and
        # calendar, which they open from the dashboard.
        categories = [c for c in categories if c is not planning]

    current = None
    in_settings = bool(
        settings_menu.get("current")
        if isinstance(settings_menu, dict)
        else getattr(settings_menu, "current", None)
    )
    if in_settings and settings is not None:
        settings.active = True
        current = settings
    else:
        match = request.resolver_match
        view_name = match.view_name if match else ""
        scored = [(link.score(view_name), link) for link in every_link]
        best = max(scored, key=lambda pair: pair[0], default=(0, None))
        if best[0] > 0:
            best[1].active = True
            current = best[1]

    remembered = saved_open(request)
    for category in categories:
        category.saved = remembered.get(category.key)
        for group in category.groups:
            group.saved = remembered.get(f"{category.key}-{group.key}")

    section = ""
    for category in categories:
        if category.active:
            section = category.label
    return {
        "dashboard": dashboard,
        "requests": requests,
        "categories": categories,
        "announcements": announcements,
        "settings": settings,
        "current": current,
        "section": section,
    }


def quick_actions(request):
    """The dashboard's shortcuts: only actions that create a record and
    have no place in the sidebar (UI/UX owner, 27 Nov 2026: the sidebar
    navigates, the dashboard acts), each for people who may take it."""
    user = request.user
    church = request.church
    labels = church.label_set
    service = labels.get("worship_service").lower()
    member = labels.get("member").lower()
    actions = []

    def add(allowed, label, url_name, icon):
        if allowed:
            actions.append((label, reverse(url_name), icon))

    add(
        is_enabled("worship", church) and user.has_perm("worship.add_worshipservice"),
        f"Create {service}",
        "worship:service_create",
        "plus",
    )
    add(
        is_enabled("announcements", church)
        and user.has_perm("announcements.add_announcement"),
        "New announcement",
        "announcements:create",
        "megaphone",
    )
    add(
        is_enabled("members", church) and user.has_perm("members.add_member"),
        f"Add {member}",
        "members:create",
        "person-plus",
    )
    return actions


def role_line(user, church):
    """The line under the church's name: "Church Administration" for its
    administrators, else the person's System Role there, else nothing."""
    role = user.role_in(church)
    if role is None:
        return ""
    return "Church Administration" if role.is_administrator else role.title
