"""Calendar: events with a date (exams, doctor's appointments...) to check them.

The difference with reminders: a reminder ALERTS at a time and disappears;
the calendar KEEPS events to ask about them ("what do I have this week?").

- Stored in data/calendar.json (never committed).
- The model never sees the whole calendar: only what it checks with the tools.
- When adding an event with a time, Echo asks whether to alert before.
- If it's connected to Google Calendar (echo/google_calendar.py), calendar.json
  is a local copy: what's added or deleted also goes to Google, and Google's
  events are downloaded on opening Echo, every 5 minutes and before every check.
"""

import json
import threading
from contextlib import suppress
from datetime import date, datetime, timedelta
from time import monotonic, sleep

from echo import google_calendar as google
from echo.config import DATA, load_config
from echo.dates import (
    complete_day,
    day_name,
    describe_moment,
    now,
    parse_day,
    parse_time,
    split_date,
    strip_accents,
    today,
    weekday_name,
)
from echo.language import current, t
from echo.tools import (
    ask_user,
    asks_for_several,
    cancelled,
    is_yes,
    matches,
    tool,
    user_request,
)
from echo.tools.reminders import schedule_alert

FILE = DATA / "calendar.json"

# How long before an event with a time to alert (if the user says yes). Changed in the settings.
ALERT_MINUTES = load_config().get("calendar", {}).get("reminder_minutes_before", 60)


# ---------------------------------------------------------------- saving and loading

# Each event: {"id": 1, "title": "Physics exam", "date": "2026-10-15", "time": "09:00"}
# "time" is "" if it's all day. With Google Calendar, also "google_id": the
# event's id in Google (without it, it hasn't been uploaded yet).

# The Spanish keys used up to v0.6: they're renamed when the file is read.
_OLD_KEYS = {"titulo": "title", "fecha": "date", "hora": "time"}

# Only one at a time changes the calendar: the sync runs in another thread,
# and without this it could overwrite an event that was just added.
_lock = threading.RLock()


def _load() -> list[dict]:
    if not FILE.exists():
        return []
    events = json.loads(FILE.read_text(encoding="utf-8"))
    return [{_OLD_KEYS.get(k, k): v for k, v in e.items()} for e in events]


def _save(events: list[dict]) -> None:
    # First to a temporary file and then swapped for the real one: whoever
    # reads at the same time (the console's bar) never sees a half-written file.
    FILE.parent.mkdir(exist_ok=True)
    temporary = FILE.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(events, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    temporary.replace(FILE)


# ---------------------------------------------------------------- Google Calendar

DAYS_BACK = 60  # what's synced: from 2 months ago...
DAYS_AHEAD = 365  # ...to a year from now
EVERY_MINUTES = 5  # how often it syncs in the background

_last_sync = 0.0  # monotonic() of the last one that worked


def sync(if_older_than: float = 0) -> None:
    """Brings the local copy up to date with Google Calendar, both ways.

    1. Uploads what was added offline (events without google_id that haven't passed).
    2. Downloads Google's events and replaces what there was on those dates:
       so what was added from the phone comes in and what was deleted there goes.
    Offline it does nothing: the calendar keeps the last copy.
    'if_older_than': seconds; if the last one was more recent, it doesn't repeat.
    """
    global _last_sync
    if not google.enabled():
        return
    if monotonic() - _last_sync < if_older_than:
        return
    # If someone else is changing the calendar (or waiting for a "yes"), later.
    if not _lock.acquire(blocking=False):
        return
    try:
        events = _load()
        for event in events:
            if not event.get("google_id") and _date(event) >= today():
                event["google_id"] = google.create(
                    event["title"], event["date"], event["time"]
                )
                _save(events)  # one by one: if it's cut, nothing is uploaded twice

        start = today() - timedelta(days=DAYS_BACK)
        end = today() + timedelta(days=DAYS_AHEAD)
        from_google = google.download(start, end)
        # The ones outside those dates stay, and the old ones never uploaded.
        kept = [
            e for e in events if not start <= _date(e) <= end or not e.get("google_id")
        ]
        next_id = max((e["id"] for e in kept), default=0)
        for number, event in enumerate(from_google, next_id + 1):
            event["id"] = number
        _save(kept + from_google)
        _last_sync = monotonic()
    except google.Offline:
        pass  # without internet: retried later
    finally:
        _lock.release()


def start_sync() -> None:
    """A background thread: syncs on opening Echo and every EVERY_MINUTES."""
    if not google.enabled():
        return

    def loop() -> None:
        while True:
            # A rare failure mustn't stop the thread: it's retried next time round.
            with suppress(Exception):
                sync()
            sleep(EVERY_MINUTES * 60)

    # daemon: when Echo closes, the thread closes with it.
    threading.Thread(target=loop, daemon=True).start()


def _delete_from_google(events: list[dict]) -> str | None:
    """Deletes from Google the ones that are there. Returns the problem, or None if all went well."""
    for event in events:
        if event.get("google_id") and google.enabled():
            try:
                google.delete(event["google_id"])
            except google.Offline as error:
                # Whatever was deleted there disappears in the next sync.
                return t("calendar_tool.google_delete_failed", error=error)
    return None


def _date(event: dict) -> date:
    return date.fromisoformat(event["date"])


def _order(event: dict) -> tuple:
    """To sort: by date and, within the day, all-day events first."""
    return (event["date"], event["time"] or "00:00")


def _describe(event: dict) -> str:
    """'Examen de física, el jueves 15 de octubre a las 09:00'."""
    when = day_name(_date(event))
    if event["time"]:
        when = t("date.at", day=when, time=event["time"])
    return f"{event['title']}, {when}"


def next_event_summary() -> str:
    """A short summary for the console's bar: 'AI assignment, Monday 16:00'."""
    moment = now()
    current_time = f"{moment:%H:%M}"
    # The ones that haven't passed (today's with a time, only if that time hasn't come).
    upcoming = [
        e
        for e in _load()
        if _date(e) > moment.date()
        or (_date(e) == moment.date() and (not e["time"] or e["time"] >= current_time))
    ]
    if not upcoming:
        return t("bar.calendar_free")
    event = min(upcoming, key=_order)
    days = (_date(event) - moment.date()).days
    if days == 0:
        when = t("date.today")
    elif days == 1:
        when = t("date.tomorrow")
    elif days < 7:
        when = weekday_name(_date(event))
    else:
        when = f"{_date(event):%d/%m}"
    if event["time"]:
        when += f" {event['time']}"
    return f"{event['title']}, {when}"


def _list(events: list[dict]) -> str:
    return "\n".join(_describe(e) + "." for e in sorted(events, key=_order))


# ---------------------------------------------------------------- periods

# Periods the calendar understands, in each language (to complete /calendar with Tab).
PERIODS = {
    "es": [
        "hoy",
        "mañana",
        "esta semana",
        "próxima semana",
        "fin de semana",
        "este mes",
        "próximo mes",
    ],
    "en": [
        "today",
        "tomorrow",
        "this week",
        "next week",
        "weekend",
        "this month",
        "next month",
    ],
}

# How many days are checked when asking about the calendar without a period.
DEFAULT_DAYS = 7

# Ways of saying "no specific period" (already without accents or case).
NO_PERIOD = (
    "",
    "proximos dias",
    "lo proximo",
    "proximamente",
    "en general",
    "next days",
    "upcoming",
    "coming days",
    "soon",
    "in general",
)
THIS_WEEK = ("esta semana", "semana", "this week", "week")
NEXT_WEEK = ("proxima semana", "semana que viene", "next week")
WEEKEND = (
    "fin de semana",
    "este fin de semana",
    "weekend",
    "this weekend",
    "the weekend",
)
THIS_MONTH = ("este mes", "mes", "this month", "month")
NEXT_MONTH = ("proximo mes", "mes que viene", "next month")


def periods() -> list[str]:
    """The periods in the current language."""
    return PERIODS[current()]


def _period_dates(period: str) -> tuple[date, date] | None:
    """'esta semana' -> (today, Sunday). Returns (start, end), both included."""
    text = strip_accents((period or "").strip().lower()).replace("_", " ")
    this_day = today()
    monday = this_day - timedelta(days=this_day.weekday())
    first_of_month = this_day.replace(day=1)
    first_of_next = (first_of_month + timedelta(days=32)).replace(day=1)

    if text in NO_PERIOD:
        # No specific period: what's coming in the next 7 days.
        return this_day, this_day + timedelta(days=DEFAULT_DAYS - 1)
    if text in THIS_WEEK:
        return this_day, monday + timedelta(days=6)
    if text in NEXT_WEEK:
        return monday + timedelta(days=7), monday + timedelta(days=13)
    if text in WEEKEND:
        saturday = monday + timedelta(days=5)
        return max(saturday, this_day), monday + timedelta(days=6)
    if text in THIS_MONTH:
        return this_day, first_of_next - timedelta(days=1)
    if text in NEXT_MONTH:
        after = (first_of_next + timedelta(days=32)).replace(day=1)
        return first_of_next, after - timedelta(days=1)
    # A single day: "hoy", "mañana", "lunes", "15/10"...
    day = parse_day(period)
    return (day, day) if day else None


def events_in_period(period: str = "") -> tuple[list[dict], date, date] | None:
    """The events of a period, sorted, with the dates it covers.

    Returns None if it doesn't understand the period. The /calendar command uses it.
    """
    dates = _period_dates(period)
    if dates is None:
        return None
    start, end = dates
    events = [e for e in _load() if start <= _date(e) <= end]
    return sorted(events, key=_order), start, end


def describe_event(event: dict) -> str:
    """'Examen de física, el jueves 15 de octubre a las 09:00'."""
    return _describe(event)


def next_event_after(day: date) -> dict | None:
    """The first event after a date (to say "the next one")."""
    after = sorted((e for e in _load() if _date(e) > day), key=_order)
    return after[0] if after else None


# ---------------------------------------------------------------- tools


@tool
def add_event(title: str, day: str = "", time: str = "") -> str:
    """Adds an event to the calendar (exam, doctor's appointment, birthday...). Use it when they say "write down", "I have an exam on...", "add to the calendar"...

    Args:
        title: What it is, for example "Physics exam" or "Dentist appointment".
        day: As they say it: "tomorrow", "the day after tomorrow", a weekday ("monday") or a date ("2026-10-15" or "15/10", day/month).
        time: The time in 24 h "HH:MM" format, for example "09:00", ONLY if they say it. If they don't say a time, empty (""): never make it up.
    """
    title = (title or "").strip()
    if not title:
        return t("calendar_tool.missing_title")
    if not (day or "").strip():
        return t("calendar_tool.missing_day")
    # The model sometimes puts "00:00" when no time was given: nobody has an
    # exam at midnight, so it's treated as "no time".
    if (time or "").strip() in ("00:00", "0:00"):
        time = ""

    time_of_day = None
    if (time or "").strip():
        time_of_day = parse_time(time)
        if time_of_day is None:
            return t("calendar_tool.bad_time")
    day_date = parse_day(complete_day(day, user_request()), time_of_day)
    if day_date is None:
        return t("tools.day_not_understood", day=day)

    with _lock:
        events = _load()
        event = {
            "id": max((e["id"] for e in events), default=0) + 1,
            "title": title,
            "date": day_date.isoformat(),
            "time": f"{time_of_day:%H:%M}" if time_of_day else "",
        }
        result = "calendar_tool.added"
        if google.enabled():
            try:
                event["google_id"] = google.create(title, event["date"], event["time"])
                result = "calendar_tool.added_google"
            except google.Offline:
                # It stays without google_id: the sync will upload it later.
                result = "calendar_tool.added_offline"
        events.append(event)
        _save(events)

    answer = t(result, event=_describe(event))
    # If it has a time and there's still time, offer an alert before (the code asks).
    if time_of_day:
        moment = datetime.combine(day_date, time_of_day).astimezone()
        alert = moment - timedelta(minutes=ALERT_MINUTES)
        if alert > datetime.now().astimezone() and ask_user(
            t("calendar_tool.alert_question", minutes=ALERT_MINUTES)
        ):
            schedule_alert(
                t("calendar_tool.alert_text", title=title, time=f"{time_of_day:%H:%M}"),
                alert,
            )
            answer += " " + t("calendar_tool.alert_set", when=describe_moment(alert))
    return answer


@tool
def view_calendar(period: str = "") -> str:
    """Says which events there are in the calendar in a period. Use it for "what's on my calendar?", "what do I have today?", "what do I have this week?", "do I have anything on Monday?"...

    Args:
        period: "next days" if the user doesn't say any period (e.g. "what's on my calendar?", "what do I have coming up?"): it checks the next 7 days. If they say one: "today", "tomorrow", "this week", "next week", "weekend", "this month", "next month" or a day ("monday", "15/10"). Use "today" only if they say "today".
    """
    dates = _period_dates(complete_day(period, user_request()))
    if dates is None:
        return t("calendar_tool.bad_period", period=period)
    start, end = dates

    sync(if_older_than=60)  # in case something was added from the phone
    every = _load()
    events = [e for e in every if start <= _date(e) <= end]
    if events:
        return _list(events)

    # Nothing in that period: it says what's next, so as not to leave it at "nothing".
    after = sorted((e for e in every if _date(e) > end), key=_order)
    if strip_accents((period or "").strip().lower()) in NO_PERIOD:
        empty = t("calendar_tool.nothing_next_days", days=DEFAULT_DAYS)
    else:
        empty = t("calendar_tool.nothing_in_period")
    if after:
        empty += " " + t("calendar_tool.next", event=_describe(after[0]))
    # "What timetable do I have on Thursday?" is usually the class timetable,
    # which is in their documents, not in the calendar.
    return f"{empty} {t('calendar_tool.try_documents')}"


@tool
def search_calendar(text: str) -> str:
    """Searches calendar events by their name. Use it for "when is the physics exam?", "when was the dentist?"...

    Args:
        text: The word or words to search for, for example "physics" or "dentist".
    """
    wanted = strip_accents((text or "").strip().lower())
    if not wanted:
        return t("calendar_tool.missing_search")
    sync(if_older_than=60)
    events = [e for e in _load() if matches(wanted, e["title"])]
    if not events:
        # Dates of exams, deadlines... are often in a timetable or a class
        # guide, not in the calendar.
        return t("calendar_tool.not_found_search", text=text)
    # First the ones that haven't passed.
    upcoming = [e for e in events if _date(e) >= today()]
    past = [e for e in events if _date(e) < today()]
    result = _list(upcoming)
    if past:
        result += f"\n{t('calendar_tool.past')}:\n" + _list(past)
    return result.strip()


@tool
def delete_event(text: str, all: bool = False) -> str:
    """Deletes one or several calendar events, finding them by their name. Call it directly, without asking first: the tool itself asks the user for confirmation.

    Args:
        text: Words of the event as the user says them, for example "dentist", "physics exam" or "appointments on the 16th".
        all: true if they want to delete ALL the matching ones ("delete both", "delete all the exams"); otherwise false.
    """
    # With the lock from start to end: while waiting for the user's "yes", the
    # sync can't change the list they were shown.
    with _lock:
        sync(if_older_than=60)
        return _delete_event(text, is_yes(all) or asks_for_several())


def _delete_event(text: str, several: bool) -> str:
    wanted = strip_accents((text or "").strip().lower())
    if not wanted:
        return t("calendar_tool.missing_delete")
    events = _load()
    found = [e for e in events if matches(wanted, e["title"])]
    if not found:
        # Is it looked for by day? ("citas del 16", "everything on 16 October").
        # Only if the name doesn't match: so "Exam topic 3" isn't read as the 3rd.
        day, rest = split_date(wanted)
        if day is not None:
            found = [
                e
                for e in events
                if _date(e) == day and matches(rest, e["title"], if_no_words=True)
            ]
    if not found:
        return t("calendar_tool.not_found", text=text)
    found.sort(key=_order)

    if len(found) > 1 and several:  # all at once
        listed = "; ".join(_describe(e) for e in found)
        if not ask_user(
            t("calendar_tool.delete_several_question", count=len(found), list=listed)
        ):
            return cancelled()
        if problem := _delete_from_google(found):
            return problem
        _save([e for e in events if e not in found])
        return t("calendar_tool.deleted_several", count=len(found), list=listed)

    if len(found) > 1:
        # Identical copies (added twice): there's no "which one" to choose, one
        # is deleted and the rest stay.
        if len({_describe(e) for e in found}) == 1:
            event = found[-1]
            if not ask_user(
                t("tools.copies_question", count=len(found), item=_describe(event))
            ):
                return cancelled()
            if problem := _delete_from_google([event]):
                return problem
            events.remove(event)
            _save(events)
            return t("tools.copy_deleted", item=_describe(event))
        options = "; ".join(_describe(e) for e in found)
        return t("calendar_tool.several", text=text, options=options)

    event = found[0]
    if not ask_user(t("calendar_tool.delete_question", event=_describe(event))):
        return cancelled()
    if problem := _delete_from_google([event]):
        return problem
    events.remove(event)
    _save(events)
    return t("calendar_tool.deleted", title=event["title"])
