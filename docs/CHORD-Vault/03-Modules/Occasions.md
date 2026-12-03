---
status: built
---

# Occasions

Weddings, baptisms, funerals and other special services: booked by the
pastor, requested by members, kept apart from worship services
([[0013-occasions-module]]). Module code `occasions`; app `apps/occasions`.
It needs [[Worship]]: Occasions counts as switched off while Worship is
off. Decisions: [[Design-Decisions]], "Adviser comments, 24 Nov", A5.

## What exists

Built in Phase 9A, A5 (2026-11-24):

- **Occasion Type** (`OccasionType`, a
  [[Code-Conventions#Church-edited lists|church-edited list]] at
  `/occasions/settings/types/`): a name and a **usual length** (15 minutes
  to a day). "Wedding" (120), "Baptism" (60) and "Funeral" (90) are seeded
  **switched off** (migration `0002_seed_occasion_types`). Switched off,
  never deleted; the list's Active switch turns a type on or off without
  opening it. **Offered publicly** (Phase 9B, off for every type until the
  church chooses) shows an active type on the church's homepage; since
  2026-11-29 it is a Yes/No switch in the list too (`switches` on its
  `SettingList`).
- **Request this service** (Phase 9B, `public_views.py`,
  `/churches/<slug>/request/<type>/`): for a public church's active,
  publicly offered type while Occasions is on; anything else is 404 to
  everyone. At a church that accepts requests from outside, a visitor
  without an account fills in the form and, on Send, makes their account
  in a pop-up (`occasions/includes/signup_modal.html`; steps: account,
  code, or sign-in for an email that has an account); the request waits
  in their session and is sent once they are signed in (28 Nov 2026,
  [[Accounts]]). At a church for its own people only, a visitor signs in
  first and comes back to the form (Django follows only a safe `next`). The church's own people may always ask;
  anyone else only while the church accepts requests from outside (403
  otherwise). Times are in that church's time zone, the usual overlap
  check applies, and the church's approvers get a notification.
- **My requests at every church** (`/churches/my-requests/`): the
  person's own requests, with the church's name; Withdraw (POST) only
  while Pending, and only one's own. Decision notifications link here.
  For people who only ask (`navigation.is_applicant`, 3 Dec 2026) it is
  the sidebar's **Requests**: see "Members who only ask", below.
- **Who sees what of a clash**: an Occasion by name only for people
  holding `occasions.view_occasion` in its church, a worship service by
  name only for the church's own people; anyone else reads "That time is
  already booked"
- **Occasion** (`Occasion`): its type, date and time, length (the type's
  usual length unless changed), **For** (who it is for, as text),
  **Officiant** (someone with a System Role in the church), **Venue**, notes and **Cancelled**. No theme,
  lineup or team. Public UUID in URLs. Every change is in the audit trail.
- **Occasion Request** (`OccasionRequest`): who asked, the type, the
  preferred date and time, For, a note for the approvers, and its status:
  **Pending**, then **Approved** (linked to the Occasion it booked),
  **Declined** (with the reason) or **Withdrawn**.
- **Rules** (`rules.py`):
  - **No double booking:** adding, moving, requesting or approving an
    occasion is refused when its time overlaps a worship service (its
    template's length) or another occasion of the same church that isn't
    cancelled; each church has its own calendar.
    Back-to-back times are fine; a cancelled booking frees its time.
    Bookings take a database lock (`BOOKINGS`), so two at once take turns.
    Since 1 Dec 2026 the other way round too: a worship service is refused
    when it overlaps an occasion ([[Worship]], "Booked time"), under the
    same lock.
  - a request needs an active type and a time that hasn't passed;
    approving may move the time and set the officiant and venue, and
    copies the request's note onto the Occasion; declining needs a
    reason; only the requester withdraws, while Pending; a decided request
    can't be decided again;
  - **who can be the officiant** (3 Dec 2026, `forms.officiants`): the
    church's active people with a System Role there. A church member with
    no role can't be chosen when approving, in New booking or in Edit
    booking, and is refused if sent anyway. The field stays optional. An
    officiant who later loses their role stays on their booking;
  - the requester gets a **Notification** (core, [[Accounts]]) when it is
    approved or declined, linking to My requests at every church; the
    church's approvers get one when a request arrives (Phase 9B).
- **The calendar** (Worship's, `/worship/calendar/`) shows occasions
  through `apps/worship/bookings.py`: with their name and a link for
  holders of `occasions.view_occasion`; as "<start> to <end> Booked" for
  everyone else, and not at all when cancelled. A clash names an occasion
  only for people who may see it. Occasions never appear in the worship
  schedule list.
- **Screens** (`/occasions/`, the Module page, which sends people who see
  occasions to the list and others to My requests):
  - **Occasions**: Upcoming and Past, with search; New booking (a pop-up);
    each occasion's page with Edit (and Cancel on the edit form);
  - **Requests** (for approvers, with the Pending count on the tab):
    Pending, then the latest 50 decided; each request's page with Approve
    and Decline, showing any clash;
  - **My requests**: Request a booking (a pop-up); Withdraw while Pending;
  - **Settings**: Booking types.
- Tests: `apps/occasions/tests/test_occasions.py` (42: setup and default
  permissions, booking and clashes with services and occasions,
  back-to-back and cancelled times, moving, the clash message, requests,
  approving, moving the time, refused approvals, declining, withdrawing,
  notifications with Teams off, every page and who may open it, the
  settings list, switching Occasions or Worship off, the calendar).

On screen the Module is called **Bookings** (the owner, 29 Nov 2026;
[[Design-Decisions]], "Bookings: one word for special events"): one
sidebar group, Management > Bookings, whose only link since 1 Dec 2026 is
All Bookings (people who only ask have Requests instead; "Bookings as one
page" and "Members who only ask", below); an Occasion Type is a "booking type" and a request a
"booking request". The church page keeps
its "Available services" heading. Code, routes and data keep the name
Occasions.

Phase 9A, A7 part 3: Booking types is in the Settings hub's "Teams and
bookings" category; the dashboard shows waiting requests to approvers
and the coming occasions to people who may see them (`dashboard.py`).

### Screens (UI/UX Phase 4, 28 Nov 2026)

Built from [[UI-UX-Master-Plan]] §10 with the shared record patterns
([[Design-System]], "Shared components"):

- **Bookings** (`occasions/list.html`): Upcoming and Past as a segmented
  filter, the search toolbar, then booking rows (a gold date tile, the
  occasion and who it is for as the row's link, the time, officiant and
  venue, a Cancelled pill, a chevron), staggered in; an empty state with
  Book a service for people who may book.
- **Book a service and Edit** (`occasions/occasion_form.html`, set on
  `OccasionFormMixin`): the same `OccasionForm` in four sections (The
  service, When, Where and who, Notes); fields, the separate date and time
  boxes and validation unchanged. `form_page.html` gained a
  `form_fields` block for this.
- **Booking details** (`occasions/detail.html`): a record header (date
  tile, title, time, Cancelled pill, Edit), a Details card as a label and
  value grid, and a Requested card beside it.
- **Service requests** (`occasions/requests.html`): Pending rows (date
  tile, link to Decide, pending pill, Decide) and
  Decided rows (approved, declined or withdrawn pill, reason); empty states.
- **Deciding** (`occasions/decide.html`): record header with the status
  pill, The request card, Approve and Decline cards.
- **My requests** (`my_requests.html`, `my_requests_everywhere.html`):
  rows with status pills; Withdraw asks first in the shared confirm dialog.
- Tests: `apps/occasions/tests/test_booking_screens.py`.

### Members who only ask (UI/UX owner, 3 Dec 2026)

[[Design-Decisions]], "Members who only ask for bookings".

- **Who:** `is_applicant` (`apps/church/navigation.py`): nothing beyond
  `MEMBER_PERMISSIONS`, not a superuser, and Bookings switched on in the
  Current Church. A Ministry changes nothing.
- **Menu:** Dashboard, Requests (a main link, with their own pending count
  at every church), Announcements, Settings, Sign Out. No permission
  changes: the schedule and calendar open from the dashboard.
- **Requests** (`my_requests_everywhere.html`): the church's name, status
  and reason of each request, the booked time when it was moved, **View
  Church** while that church's page is public, and Request a booking (the
  pop-up, for the Current Church).
- **Church panel:** the church of their latest request, else the Current
  Church; linked only while its page is public.
- The templates read `applicant` (`OwnRequests` in
  `occasions/context_processors.py`), which nobody else has. Tests: `apps/occasions/tests/test_applicant_menu.py`.

### Administrators' own requests (UI/UX owner, 3 Dec 2026)

- **My Requests** sits beside All Bookings for people who approve and also
  hold `church.change_churchprofile` (`has_own_requests_link` in
  `church/navigation.py`; by default administrators). Each link has its own
  count: All Bookings the church's waiting requests, My Requests the
  person's own pending ones at every church.
- The page is My requests at every church, with Request a booking
  (`request_popup`), View Church and the decline reason. All Bookings keeps
  New booking. Approving is unchanged, one's own requests included.
- Nobody else approves by default (decision 0019). Someone with Temporary
  Admin access approves without `church.change_churchprofile`, so they have
  All Bookings only.
  Tests: `apps/occasions/tests/test_my_requests_admin.py`.

### Bookings as one page (the owner, 1 Dec 2026)

[[Design-Decisions]], "Bookings as one page".

- **Tabs** (`occasions/includes/bookings_head.html`, context from
  `BookingsPageMixin` in `views.py`): the list, Requests and My requests
  share one header ("Bookings", or "My requests" for people who don't see
  the church's bookings) and a segmented filter: Upcoming and Past
  (`occasions.view_occasion`), Requests with the waiting count
  (`occasions.approve_occasion`), else My requests
  (`occasions.request_occasion`). One tab: no tab bar. The sidebar's one
  link is All Bookings (people who only ask: Requests), current on
  every Occasions page, with the waiting count.
- **Pop-ups** (`occasions/includes/booking_popup.html`,
  `occasions/static/occasions/booking_popup.js`, `.chord-wizard__panel`
  in `components.css`): the header's button opens New booking (people with
  `occasions.add_occasion`) or Request a booking (people who may request,
  while a type is switched on) over the page, one step at a time. The steps
  are each form's `STEPS` (`forms.py`, read by `form_steps()`): New booking
  is The service, When, Where and who, Notes; Request a booking is The
  service, When, Note. No step list above them: the footer says "Step 1
  of 4". The full pages show the same steps as sections.
  Without a switched-on type, New booking says so and links to Booking
  types.
- **Checking each step** (`PopupFormMixin`): the pop-up posts the form with
  `Accept: application/json`; with `check` nothing is saved and the answer
  is every field's errors plus the chosen time's problem
  (`OccasionForm.time_problem`, `OccasionRequestForm.time_problem`, from
  `rules.why_not_free` and `rules.why_not_requestable`). The pop-up shows
  those of the steps done so far. Saving answers `{"redirect": url}` (the
  new booking, or My requests) or the errors (400).
- Any link to the form's page (the header button, the empty state's)
  opens the pop-up; without JavaScript it opens the page. Edit and
  deciding a request stay pages.
- Tests: `apps/occasions/tests/test_booking_popup.py`; walked through in
  headless Chrome (both pop-ups, a clash, Back, Enter,
  saving, a phone width, dark mode).

### Screens (UI/UX v5, 2 Dec 2026)

Switching tabs, searching and paging change only the list and keep one
address ([[Design-System]], "One page, many sections"); saving a pop-up
refreshes the list in place. The tabs are as the lead developer built them; the
Requests tab's waiting count is a gold chip. The New booking and Request a
booking pop-ups show the step's name and a progress bar beside "Step 1 of
4", Cancel on the first step, a steady width and a slide between steps,
and open as a sheet on phones ([[Design-System]], "Step-by-step pop-ups").
Their fields, steps and checks are unchanged: the booking forms wait for an
official benchmark (wedding, baptism and other forms) before any field
changes.

Edit booking, and Decide (Approve and Decline), open in pop-ups; their pages
still work on their own.

## Permissions

| Permission                          | Allows                                          | Held by (System Roles) |
| ----------------------------------- | ----------------------------------------------- | ------------- |
| `occasions.view_occasion`           | Seeing occasions in full (list, page, calendar) | Administrator |
| `occasions.add_occasion` / `change_occasion` | Adding, editing and cancelling occasions | Administrator |
| `occasions.*_occasiontype`          | The Occasion types settings                     | Administrator |
| `occasions.request_occasion`        | Requesting; My requests                         | Every church member |
| `occasions.approve_occasion`        | Approving and declining requests                | Administrator |

The Administrator holds every permission, and an Editor given Temporary Admin
Access holds these too while it is on ([[0020-temporary-admin-access]]).
Everyone else sees
others' occasions only as "Booked" ([[0019-scheduler-and-editor-jobs]]:
the owner gave occasions to the Administrator alone).

## Church settings this module depends on

- The **Occasion Types** list: names, usual lengths, which are switched on.
- Service Templates' usual length ([[Worship]]), which sets how long a
  worship service books.
- Who holds the permissions above.
- The church's time zone (Church Profile).
- Whether Occasions is switched on (and Worship, which it needs).

## Open questions

- "For" is text, not linked to Member records (Worship and Occasions don't
  depend on Members).
- Scheduling a worship service doesn't check for clashes with occasions;
  only occasions are checked. Ask the owner if a warning is wanted there.
