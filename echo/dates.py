"""Date helpers shared by several tools (reminders, calendar...).

Golden rule: dates are worked out by the code, not by the model. Small models
often miscount days ("el lunes" -> Saturday the 10th).

Two halves:
- Reading what the user wrote ("viernes 16", "16 de octubre", "15/10").
- Writing dates for the user and the model ("el viernes 16 de octubre",
  "on Friday 16 October"), in the current language. Numeric dates are always
  day/month, in English too.
"""

import re
from datetime import date, datetime, time, timedelta

from echo import language
from echo.language import t

# Names written by hand, so they don't depend on the Windows language.
WEEKDAYS = {
    "es": ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"],
    "en": [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
    ],
}
MONTHS = {
    "es": [
        "enero",
        "febrero",
        "marzo",
        "abril",
        "mayo",
        "junio",
        "julio",
        "agosto",
        "septiembre",
        "octubre",
        "noviembre",
        "diciembre",
    ],
    "en": [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ],
}
# What the user writes is read in Spanish (English: phase 7, step 3).
_WEEKDAYS_ES = [w.translate(str.maketrans("áéíóú", "aeiou")) for w in WEEKDAYS["es"]]
_MONTHS_ES = MONTHS["es"]


def now() -> datetime:
    """The current time, with the computer's time zone (it knows about
    daylight saving time)."""
    return datetime.now().astimezone()


def today() -> date:
    return now().date()


def to_int(value) -> int:
    """The model sometimes sends numbers as text ("15"): convert them."""
    try:
        return max(0, int(float(value or 0)))
    except (TypeError, ValueError):
        return 0


def strip_accents(text: str) -> str:
    """Removes accents (the ñ stays: "mañana" is still "mañana")."""
    return text.translate(str.maketrans("áéíóú", "aeiou"))


# ---------------------------------------------------------------- reading


def parse_time(text: str) -> time | None:
    """'09:30' or '9:30' -> time(9, 30). None if it isn't a valid time."""
    try:
        hours, minutes = (text or "").strip().split(":")
        return time(int(hours), int(minutes))
    except ValueError:
        return None


def parse_day(day: str, time_of_day: time | None = None) -> date | None:
    """Turns 'hoy', 'mañana', 'pasado mañana', 'lunes'... or a date
    ('2026-10-15', '15/10', '15/10/2026', 'viernes 16', '16 de octubre',
    'el 16') into an actual day. None if it isn't understood.

    With a weekday, the next one with that name. If it's today and the time
    has already passed, the one next week.
    """
    day = strip_accents((day or "hoy").strip().lower()).removeprefix("el ")
    # "próximo martes" and "martes que viene" = next Tuesday
    day = day.removeprefix("proximo ").removesuffix(" que viene")
    this_day = today()
    if day in ("", "hoy"):
        return this_day
    if day == "mañana":
        return this_day + timedelta(days=1)
    if day == "pasado mañana":
        return this_day + timedelta(days=2)
    if day in _WEEKDAYS_ES:
        ahead = (_WEEKDAYS_ES.index(day) - this_day.weekday()) % 7
        if ahead == 0 and time_of_day is not None and time_of_day <= now().time():
            ahead = 7
        return this_day + timedelta(days=ahead)
    spoken = _spoken_date(day, this_day)
    if spoken is not None:
        return spoken
    try:
        if "-" in day:  # 2026-10-15
            return date.fromisoformat(day)
        parts = [int(p) for p in day.split("/")]  # 15/10 or 15/10/2026
        if len(parts) == 3:
            return date(parts[2], parts[1], parts[0])
        if len(parts) == 2:  # no year: this year, or next if it has passed
            result = date(this_day.year, parts[1], parts[0])
            return (
                result if result >= this_day else result.replace(year=this_day.year + 1)
            )
    except ValueError:
        pass
    return None


def _spoken_date(day: str, this_day: date) -> date | None:
    """Dates as people say them: 'viernes 16', 'el 16', 'día 16', '16 de
    octubre', 'viernes 16 de octubre de 2026'. The weekday is ignored: the
    number wins. Without a month, the next 16th (this month, or next if it has
    passed); without a year, this year (or next if it has passed)."""
    pattern = (
        rf"(?:(?:{'|'.join(_WEEKDAYS_ES)}),? )?(?:dia )?(\d{{1,2}})"
        rf"(?: de ({'|'.join(_MONTHS_ES)}))?(?:,? de (\d{{4}}))?"
    )
    found = re.fullmatch(pattern, day)
    if not found:
        return None
    day_number, month, year = found.groups()
    try:
        if month is None:  # "el 16": this month or the next
            result = this_day.replace(day=int(day_number))
            if result < this_day:
                next_month = this_day.replace(day=1) + timedelta(days=32)
                result = next_month.replace(day=int(day_number))
            return result
        result = date(
            int(year or this_day.year), _MONTHS_ES.index(month) + 1, int(day_number)
        )
        if year is None and result < this_day:
            result = result.replace(year=this_day.year + 1)
        return result
    except ValueError:  # 31 February...
        return None


def complete_day(day: str, message: str) -> str:
    """If the model sends just 'viernes' but the user wrote 'el viernes 16',
    returns 'viernes 16'.

    The model sometimes drops the number when passing the day to the tool, and
    a bare "viernes" is next Friday (the 9th instead of the 16th). The user's
    message is the reliable source: if it has that weekday followed by a
    number, that's used.
    """
    clean = strip_accents((day or "").strip().lower()).removeprefix("el ")
    if clean not in _WEEKDAYS_ES:
        return day  # it already has a number, or it's "mañana", "15/10"...
    months = "|".join(_MONTHS_ES)
    found = re.search(
        rf"\b{clean},? (\d{{1,2}}(?: de (?:{months}))?(?:,? de \d{{4}})?)\b",
        strip_accents((message or "").lower()),
    )
    return f"{clean} {found.group(1)}" if found else day


def split_date(text: str) -> tuple[date | None, str]:
    """Looks for a date inside a text: 'citas del 16 de octubre' ->
    (16 October, 'citas del'). Without one, (None, text)."""
    clean = strip_accents((text or "").lower())
    weekdays = "|".join(_WEEKDAYS_ES)
    pattern = (  # the forms with "/" and "-" first: otherwise "16/10" would give "16"
        r"\b\d{1,2}/\d{1,2}(?:/\d{4})?\b|\b\d{4}-\d{2}-\d{2}\b"
        rf"|\b(?:(?:{weekdays}),? )?(?:dia )?\d{{1,2}}(?: de (?:{'|'.join(_MONTHS_ES)}))?(?:,? de \d{{4}})?\b"
        rf"|\bpasado mañana\b|\bmañana\b|\bhoy\b|\b(?:{weekdays})\b"
    )
    for found in re.finditer(pattern, clean):
        result = parse_day(found.group())
        if result is not None:
            rest = (clean[: found.start()] + clean[found.end() :]).strip()
            return result, rest
    return None, text


# ---------------------------------------------------------------- writing


def weekday_name(day: date) -> str:
    """'viernes' / 'Friday'."""
    return WEEKDAYS[language.current()][day.weekday()]


def month_name(month: int) -> str:
    """'octubre' / 'October'."""
    return MONTHS[language.current()][month - 1]


def long_date(day: date) -> str:
    """'viernes 16 de octubre' / 'Friday 16 October'."""
    return t(
        "date.long",
        weekday=weekday_name(day),
        day=day.day,
        month=month_name(day.month),
    )


def short_date(day: date) -> str:
    """'hoy', 'mañana' or 'jueves 15 oct' (for tables)."""
    difference = (day - today()).days
    if difference == 0:
        return f"[bold accent2]{t('date.today')}[/]"
    if difference == 1:
        return f"[accent2]{t('date.tomorrow')}[/]"
    return f"{weekday_name(day)} {day.day} {month_name(day.month)[:3]}"


def day_name(day: date) -> str:
    """'hoy' / 'mañana' / 'el jueves 15 de octubre' (with the year if it isn't
    this one). In English: 'today' / 'tomorrow' / 'on Thursday 15 October'."""
    this_day = today()
    if day == this_day:
        return t("date.today")
    if day == this_day + timedelta(days=1):
        return t("date.tomorrow")
    text = t(
        "date.on_day",
        weekday=weekday_name(day),
        day=day.day,
        month=month_name(day.month),
    )
    if day.year != this_day.year:
        text += t("date.year", year=day.year)
    return text


def describe_moment(moment: datetime) -> str:
    """'hoy a las 18:30' / 'el lunes 5 de octubre a las 09:00' (English:
    'today at 18:30')."""
    return t("date.at", day=day_name(moment.date()), time=f"{moment:%H:%M}")


def time_until(moment: datetime) -> str:
    """'en 5 min', 'en 2 h 10 min', 'en 3 días' (English: 'in 5 min'...)."""
    minutes = max(0, round((moment - now()).total_seconds() / 60))
    if minutes < 60:
        return t("date.in_minutes", minutes=minutes)
    if minutes < 24 * 60:
        hours, rest = divmod(minutes, 60)
        if rest:
            return t("date.in_hours_minutes", hours=hours, minutes=rest)
        return t("date.in_hours", hours=hours)
    days = round(minutes / (24 * 60))
    return t("date.in_one_day") if days == 1 else t("date.in_days", days=days)
