"""Timers and reminders.

A timer is a reminder "in X minutes", so both use the same system:
- Stored in data/reminders.json (never committed), so they survive even if
  Echo closes. If an alert was due with Echo closed, it alerts on opening.
- A background thread (a "mini program" running at the same time as the chat)
  checks every second whether an alert is due and calls the alert function
  main.py gives it (a message in the chat + sound + Windows notification).
"""

import json
import threading
from collections.abc import Callable
from datetime import datetime, timedelta

from echo.config import DATA
from echo.dates import (
    complete_day,
    describe_moment,
    now,
    parse_day,
    parse_time,
    strip_accents,
    to_int,
)
from echo.language import t
from echo.tools import (
    ask_user,
    asks_for_several,
    cancelled,
    is_yes,
    matches,
    tool,
    user_request,
)

FILE = DATA / "reminders.json"

# The reminders: {"id": 1, "text": "...", "when": "2026-10-03T10:00:00"}
# The Lock stops the alerts thread and the chat from touching it at once.
_lock = threading.Lock()
_reminders: list[dict] = []

# The Spanish keys used up to v0.6: they're renamed when the file is read.
_OLD_KEYS = {"texto": "text", "cuando": "when"}


# ---------------------------------------------------------------- saving and loading


def _load() -> None:
    global _reminders
    if FILE.exists():
        saved = json.loads(FILE.read_text(encoding="utf-8"))
        _reminders = [{_OLD_KEYS.get(k, k): v for k, v in r.items()} for r in saved]


def _save() -> None:
    FILE.parent.mkdir(exist_ok=True)
    FILE.write_text(
        json.dumps(_reminders, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _when(reminder: dict) -> datetime:
    return datetime.fromisoformat(reminder["when"])


def schedule_alert(text: str, moment: datetime) -> dict:
    """Saves an alert for a specific moment. The tools here use it, and so do
    others (e.g. the calendar, to alert before an event)."""
    with _lock:
        new_id = max((r["id"] for r in _reminders), default=0) + 1
        reminder = {
            "id": new_id,
            "text": text,
            "when": moment.isoformat(timespec="seconds"),
        }
        _reminders.append(reminder)
        _save()
    return reminder


def pending() -> list[tuple[datetime, str]]:
    """The pending reminders as (when, text), from the nearest to the farthest.
    The /reminders command uses it."""
    with _lock:
        return sorted((_when(r), r["text"]) for r in _reminders)


def pending_summary() -> str:
    """A short summary for the console's bar: '2 reminders · next: ...'."""
    with _lock:
        waiting = sorted(_reminders, key=_when)
    if not waiting:
        return t("bar.no_reminders")
    first = waiting[0]
    count = (
        t("bar.one_reminder")
        if len(waiting) == 1
        else t("bar.reminders", count=len(waiting))
    )
    when = describe_moment(_when(first))
    return t("bar.next_reminder", count=count, text=first["text"], when=when)


# ---------------------------------------------------------------- alerts in the background


def start_alerts(alert: Callable[[str], None]) -> None:
    """Starts the thread that alerts when it's time. main.py calls it on startup.

    'alert' receives the alert's text and takes care of showing it.
    """
    _load()

    def watch() -> None:
        while True:
            moment = now()
            with _lock:
                due = [r for r in _reminders if _when(r) <= moment]
                if due:
                    _reminders[:] = [r for r in _reminders if r not in due]
                    _save()
            for r in due:
                delay = moment - _when(r)
                # If it went by with Echo closed, it says so.
                text = r["text"]
                if delay > timedelta(minutes=1):
                    text += " " + t(
                        "reminders_tool.was_for", when=describe_moment(_when(r))
                    )
                alert(text)
            threading.Event().wait(1)  # wait 1 second

    # daemon=True: the thread closes by itself when Echo closes.
    threading.Thread(target=watch, daemon=True, name="alerts").start()


# ---------------------------------------------------------------- tools


@tool
def set_timer(
    hours: int = 0, minutes: int = 0, seconds: int = 0, name: str = ""
) -> str:
    """Sets a timer that alerts when the time is up. Use it for "set a timer for 10 minutes", "alert me in 30 seconds", "an hour and a half timer"...

    Args:
        hours: Hours it lasts (0 if none).
        minutes: Minutes it lasts (0 if none).
        seconds: Seconds it lasts (0 if none).
        name: What it's for, for example "pasta". Empty ("") if they don't say.
    """
    duration = timedelta(
        hours=to_int(hours), minutes=to_int(minutes), seconds=to_int(seconds)
    )
    if not timedelta(0) < duration <= timedelta(hours=24):
        return t("reminders_tool.bad_duration")
    moment = now() + duration

    name = (name or "").strip()
    timer = t("reminders_tool.timer")
    if not name:
        text = timer
    elif strip_accents(name.lower()).startswith(strip_accents(timer.lower())):
        # The model sometimes already uses "Timer for 10 minutes" as the name:
        # without this it would become "Timer for Timer for 10 minutes".
        text = name[0].upper() + name[1:]
    else:
        text = t("reminders_tool.timer_for", name=name)
    schedule_alert(text, moment)
    return t("reminders_tool.timer_set", duration=duration, time=f"{moment:%H:%M:%S}")


def _day_not_understood(day: str) -> str:
    return t("tools.day_not_understood", day=day)


@tool
def create_reminder(
    text: str, day: str = "", time: str = "", in_minutes: int = 0
) -> str:
    """Creates a reminder that will alert at a specific moment. Use it for "remind me tomorrow at 10 to call the doctor", "remind me on Monday...", "remind me in 20 minutes to take the laundry out"...

    Args:
        text: What to remember, for example "Call the doctor".
        day: As they say it: "today", "tomorrow", "the day after tomorrow", a weekday ("monday") or a date ("2026-10-15" or "15/10", day/month). Empty ("") if they say "in X minutes".
        time: The time in 24 h "HH:MM" format, for example "09:30" or "18:00". Empty ("") if they say "in X minutes".
        in_minutes: If they say "in X minutes or hours", the minutes (2 hours = 120). 0 if they give a day and time.
    """
    text = (text or "").strip()
    if not text:
        return t("reminders_tool.missing_text")

    minutes = to_int(in_minutes)
    if minutes > 0:
        moment = now() + timedelta(minutes=minutes)
    else:
        time_of_day = parse_time(time)
        if time_of_day is None:
            return t("reminders_tool.missing_time")
        day_date = parse_day(complete_day(day, user_request()), time_of_day)
        if day_date is None:
            return _day_not_understood(day)
        # The computer's local time, with its time zone.
        moment = datetime.combine(day_date, time_of_day).astimezone()
        if moment <= now():
            return t("reminders_tool.past")

    schedule_alert(text, moment)
    return t("reminders_tool.saved", when=describe_moment(moment), text=text)


@tool
def list_reminders() -> str:
    """Lists the pending reminders and timers. Use it when asked which reminders they have."""
    with _lock:
        waiting = sorted(_reminders, key=_when)
    if not waiting:
        return t("reminders_tool.none")
    return "\n".join(f"{r['text']}, {describe_moment(_when(r))}." for r in waiting)


def _describe(reminder: dict) -> str:
    return f"{reminder['text']} ({describe_moment(_when(reminder))})"


def _remove(reminders: list[dict]) -> None:
    with _lock:
        for r in reminders:
            if r in _reminders:  # in case one went off while asking
                _reminders.remove(r)
        _save()


@tool
def delete_reminder(text: str, all: bool = False) -> str:
    """Deletes or cancels one or several pending reminders or timers, finding them by what they say. Call it directly, without asking first: the tool itself asks the user for confirmation.

    Args:
        text: Words of the reminder, for example "doctor" or "timer".
        all: true if they want to delete ALL the matching ones ("delete both", "remove all the timers"); otherwise false.
    """
    wanted = strip_accents((text or "").strip().lower())
    if not wanted:
        return t("reminders_tool.missing_delete")
    with _lock:
        found = [r for r in _reminders if matches(wanted, r["text"])]
    if not found:
        return t("reminders_tool.not_found", text=text)

    if len(found) > 1 and (is_yes(all) or asks_for_several()):  # all at once
        listed = "; ".join(_describe(r) for r in found)
        if not ask_user(
            t("reminders_tool.delete_several_question", count=len(found), list=listed)
        ):
            return cancelled()
        _remove(found)
        return t("reminders_tool.deleted_several", count=len(found), list=listed)

    if len(found) > 1:
        # Identical copies: one is deleted and the rest stay.
        if len({_describe(r) for r in found}) == 1:
            r = found[-1]
            if not ask_user(
                t("tools.copies_question", count=len(found), item=_describe(r))
            ):
                return cancelled()
            _remove([r])
            return t("tools.copy_deleted", item=_describe(r))
        options = "; ".join(_describe(r) for r in found)
        return t("reminders_tool.several", text=text, options=options)

    r = found[0]
    if not ask_user(t("reminders_tool.delete_question", item=_describe(r))):
        return cancelled()
    _remove([r])
    return t("reminders_tool.deleted", text=r["text"])
