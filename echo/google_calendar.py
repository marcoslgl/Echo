"""Connection with Google Calendar (optional): Echo's calendar is synced with
the user's Google calendar both ways.

How: a small Google Apps Script program (extras/google_calendar.gs) lives in
the user's Google account and works on their calendar. Echo sends requests to
its web address with a secret key. No Google Cloud project and no permission
that expires: it's granted once when installing the script.

- Only used if google_calendar.enabled is true in the settings and .env has
  GOOGLE_SCRIPT_URL and GOOGLE_SCRIPT_KEY (.env is never committed).
- Test the connection:  .venv\\Scripts\\python.exe -m echo.google_calendar
- No libraries: the requests use urllib, which comes with Python.

The messages to the script keep their Spanish keys ("clave", "accion",
"listar"...): they are the protocol of the script already published in the
user's account, and changing them would force publishing it again.
"""

import json
import os
import urllib.request
from datetime import date, datetime, time, timedelta

from dotenv import load_dotenv

from echo.config import ROOT, load_config
from echo.dates import today
from echo.language import t

load_dotenv(ROOT / ".env")  # puts the variables of .env in os.environ

_CONFIG = load_config().get("google_calendar", {})
CALENDAR_ID = _CONFIG.get("calendar_id") or "primary"
URL = os.environ.get("GOOGLE_SCRIPT_URL", "").strip()
# Up to v0.6 it was called GOOGLE_SCRIPT_CLAVE: that name still works.
KEY = (
    os.environ.get("GOOGLE_SCRIPT_KEY") or os.environ.get("GOOGLE_SCRIPT_CLAVE") or ""
).strip()
TIMEOUT = 15  # seconds at most per request: without internet, it mustn't hang
DURATION_MINUTES = 60  # an event with a time lasts this in Google (Echo has no end)


class Offline(Exception):
    """Google couldn't be reached (no internet, wrong key...)."""


def enabled() -> bool:
    """Is the calendar connected to Google?"""
    return bool(_CONFIG.get("enabled")) and bool(URL) and bool(KEY)


def _request(action: str, **data) -> dict:
    """Sends a request to the script and returns its answer. Offline if it fails.

    Google answers the request with a redirect to another address, where the
    answer is: urllib follows it by itself.
    """
    body = json.dumps(
        {"clave": KEY, "accion": action, "calendario": CALENDAR_ID, **data}
    ).encode("utf-8")
    request = urllib.request.Request(
        URL,
        data=body,
        headers={"Content-Type": "application/json", "User-Agent": "Echo"},
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            text = response.read().decode("utf-8")
    except Exception as error:
        raise Offline(t("google.offline", error=error)) from error
    try:
        result = json.loads(text)
    except ValueError as error:
        # Usually a Google page (script badly published or without permission).
        raise Offline(t("google.bad_answer")) from error
    if "error" in result:
        raise Offline(f"Google Calendar: {result['error']}")
    return result


# ---------------------------------------------------------------- Google to Echo


def _to_event(item: dict) -> dict:
    """A Google event in the format of Echo's calendar."""
    start = item.get("start", {})
    if "dateTime" in start:  # with a time: converted to this computer's time
        moment = datetime.fromisoformat(start["dateTime"]).astimezone()
        day, hour = moment.date().isoformat(), f"{moment:%H:%M}"
    else:  # all day
        day, hour = start.get("date", ""), ""
    return {
        "titulo": (item.get("summary") or t("google.untitled")).strip(),
        "fecha": day,
        "hora": hour,
        "google_id": item["id"],
    }


def download(start: date, end: date) -> list[dict]:
    """Google events between two dates (both included), in Echo's format.

    Repeating events (every Monday...) arrive as single days.
    """
    first = datetime.combine(start, time.min).astimezone()
    last = datetime.combine(end + timedelta(days=1), time.min).astimezone()
    items = _request("listar", desde=first.isoformat(), hasta=last.isoformat())
    return [_to_event(i) for i in items.get("items", []) if i.get("start")]


# ---------------------------------------------------------------- Echo to Google


def create(title: str, day: str, hour: str) -> str:
    """Creates the event in Google and returns its id."""
    when_day = date.fromisoformat(day)
    if hour:
        begins = datetime.combine(when_day, time.fromisoformat(hour)).astimezone()
        ends = begins + timedelta(minutes=DURATION_MINUTES)
        when = {
            "start": {"dateTime": begins.isoformat()},
            "end": {"dateTime": ends.isoformat()},
        }
    else:  # all day: in Google the end is the next day (not included)
        when = {
            "start": {"date": when_day.isoformat()},
            "end": {"date": (when_day + timedelta(days=1)).isoformat()},
        }
    return _request("crear", evento={"summary": title, **when})["id"]


def delete(google_id: str) -> None:
    """Deletes the event from Google (if it was already gone, the script doesn't fail)."""
    _request("borrar", id=google_id)


# ---------------------------------------------------------------- testing


def test() -> None:
    """Checks the connection by counting the events of the next 30 days."""
    if not (URL and KEY):
        print(t("google.missing_env"))
        return
    this_day = today()
    try:
        events = download(this_day, this_day + timedelta(days=30))
    except Offline as error:
        print(t("google.not_working", error=error))
        return
    print(t("google.working", count=len(events)))
    if not _CONFIG.get("enabled"):
        print(t("google.not_enabled"))


if __name__ == "__main__":
    test()
