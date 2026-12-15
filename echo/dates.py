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

# What the user writes is understood in both languages, whatever the current
# one is: "viernes 16", "Friday the 16th", "16 de octubre", "October 16th".
_WEEKDAY_NAMES = {
    **{strip_accents(w): i for i, w in enumerate(WEEKDAYS["es"])},
    **{w.lower(): i for i, w in enumerate(WEEKDAYS["en"])},
    **{w.lower()[:3]: i for i, w in enumerate(WEEKDAYS["en"])},  # mon, tue...
    "tues": 1,
    "thur": 3,
    "thurs": 3,
}
_MONTH_NAMES = {
    **{m: i for i, m in enumerate(MONTHS["es"], 1)},
    **{m.lower(): i for i, m in enumerate(MONTHS["en"], 1)},
    **{m.lower()[:3]: i for i, m in enumerate(MONTHS["en"], 1)},  # jan, feb...
    "setiembre": 9,
    "sept": 9,
}
_WEEKDAYS = "|".join(sorted(_WEEKDAY_NAMES, key=len, reverse=True))
_MONTHS = "|".join(sorted(_MONTH_NAMES, key=len, reverse=True))

# Days counted from today.
_RELATIVE = {
    "hoy": 0,
    "esta noche": 0,
    "today": 0,
    "tonight": 0,
    "mañana": 1,
    "tomorrow": 1,
    "pasado mañana": 2,
    "the day after tomorrow": 2,
    "day after tomorrow": 2,
}
# Words that go before a day and don't change it: "el lunes", "on Monday",
# "next Friday" and "próximo viernes" (the coming one), "this Friday"...
_PREFIXES = ("el ", "on ", "the ", "this ", "next ", "proximo ", "proxima ", "este ")
# Words that don't count inside a spoken date ("16 de octubre", "the 16th of October").
_FILLERS = {"de", "del", "dia", "el", "the", "of", "on"}


def _clean(text: str) -> str:
    """Lowercase, without accents, ordinals ("16th" -> "16"), commas or double spaces."""
    text = strip_accents((text or "").strip().lower())
    text = re.sub(r"(\d)(?:st|nd|rd|th|º|ª)\b", r"\1", text)
    return " ".join(text.replace(",", " ").split())


def parse_time(text: str) -> time | None:
    """'09:30', '9:30', '9.30', '9:30 pm', '3pm' or '15h' -> a time. None if
    it isn't a valid time."""
    clean = (text or "").strip().lower().replace(".", ":").replace(" ", "")
    found = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(am|pm|a:m:|p:m:|h)?", clean)
    if not found:
        return None
    hours, minutes, suffix = (
        int(found.group(1)),
        int(found.group(2) or 0),
        found.group(3),
    )
    if found.group(2) is None and suffix is None:
        return None  # a bare number isn't a time ("10" could be the 10th)
    if suffix and suffix.startswith("p") and hours < 12:
        hours += 12
    elif suffix and suffix.startswith("a") and hours == 12:
        hours = 0
    try:
        return time(hours, minutes)
    except ValueError:
        return None


def parse_day(day: str, time_of_day: time | None = None) -> date | None:
    """Turns 'hoy', 'mañana', 'tomorrow', 'lunes', 'next Friday'... or a date
    ('2026-10-15', '15/10', '15/10/2026', 'viernes 16', '16 de octubre',
    'el 16', 'Friday the 16th', 'October 16') into an actual day. None if it
    isn't understood. Numeric dates are day/month in both languages.

    With a weekday, the next one with that name. If it's today and the time
    has already passed, the one next week.
    """
    day = _clean(day) or "hoy"
    this_day = today()
    if day in _RELATIVE:
        return this_day + timedelta(days=_RELATIVE[day])
    # "el lunes", "next Friday", "martes que viene"...
    # "next"/"próximo"/"que viene" never mean today: "next Tuesday" said on a
    # Tuesday is the one next week.
    not_today = day.startswith(("next ", "proximo ", "proxima ")) or day.endswith(
        " que viene"
    )
    changed = True
    while changed:
        changed = False
        for prefix in _PREFIXES:
            if day.startswith(prefix):
                day, changed = day.removeprefix(prefix), True
    day = day.removesuffix(" que viene")
    if day in _RELATIVE:
        return this_day + timedelta(days=_RELATIVE[day])
    if day in _WEEKDAY_NAMES:
        ahead = (_WEEKDAY_NAMES[day] - this_day.weekday()) % 7
        if ahead == 0 and (
            not_today or (time_of_day is not None and time_of_day <= now().time())
        ):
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
    octubre', 'viernes 16 de octubre de 2026', 'Friday 16', 'the 16th',
    'October 16th 2026', '16 October'. The weekday is ignored: the number wins.
    Without a month, the next 16th (this month, or next if it has passed);
    without a year, this year (or next if it has passed)."""
    words = [w for w in day.split() if w not in _FILLERS]
    if words and words[0] in _WEEKDAY_NAMES:
        words = words[1:]  # the weekday doesn't count
    number = month = year = None
    if len(words) >= 2 and words[0] in _MONTH_NAMES and words[1].isdigit():
        month, number, rest = words[0], words[1], words[2:]  # "october 16"
    elif words and words[0].isdigit() and len(words[0]) <= 2:
        number, rest = words[0], words[1:]  # "16", "16 octubre"
        if rest and rest[0] in _MONTH_NAMES:
            month, rest = rest[0], rest[1:]
    else:
        return None
    if rest and len(rest[0]) == 4 and rest[0].isdigit() and month:
        year, rest = rest[0], rest[1:]
    if rest:
        return None  # something else that isn't a date
    try:
        if month is None:  # "el 16": this month or the next
            result = this_day.replace(day=int(number))
            if result < this_day:
                next_month = this_day.replace(day=1) + timedelta(days=32)
                result = next_month.replace(day=int(number))
            return result
        result = date(int(year or this_day.year), _MONTH_NAMES[month], int(number))
        if year is None and result < this_day:
            result = result.replace(year=this_day.year + 1)
        return result
    except ValueError:  # 31 February...
        return None


def complete_day(day: str, message: str) -> str:
    """If the model sends just 'viernes' but the user wrote 'el viernes 16',
    returns 'viernes 16' (also 'Friday' + 'on Friday the 16th').

    The model sometimes drops the number when passing the day to the tool, and
    a bare "viernes" is next Friday (the 9th instead of the 16th). The user's
    message is the reliable source: if it has that weekday followed by a
    number, that's used.
    """
    clean = _clean(day)
    for prefix in _PREFIXES:
        clean = clean.removeprefix(prefix)
    if clean not in _WEEKDAY_NAMES:
        return day  # it already has a number, or it's "mañana", "15/10"...
    found = re.search(
        rf"\b{clean} (?:the )?(\d{{1,2}}(?: (?:de |of )?(?:{_MONTHS}))?(?: (?:de )?\d{{4}})?)\b",
        _clean(message),
    )
    return f"{clean} {found.group(1)}" if found else day


def split_date(text: str) -> tuple[date | None, str]:
    """Looks for a date inside a text: 'citas del 16 de octubre' ->
    (16 October, 'citas del'), 'appointments on October 16' -> (16 October,
    'appointments on'). Without one, (None, text)."""
    clean = _clean(text)
    pattern = (  # the forms with "/" and "-" first: otherwise "16/10" would give "16"
        r"\b\d{1,2}/\d{1,2}(?:/\d{4})?\b|\b\d{4}-\d{2}-\d{2}\b"
        rf"|\b(?:(?:{_MONTHS}) \d{{1,2}}(?: \d{{4}})?)\b"
        rf"|\b(?:(?:{_WEEKDAYS}) )?(?:dia |the )?\d{{1,2}}"
        rf"(?: (?:de |of )?(?:{_MONTHS}))?(?: (?:de )?\d{{4}})?\b"
        r"|\b(?:the )?day after tomorrow\b|\bpasado mañana\b|\bmañana\b|\bhoy\b"
        rf"|\btoday\b|\btomorrow\b|\b(?:{_WEEKDAYS})\b"
    )
    for found in re.finditer(pattern, clean):
        result = parse_day(found.group())
        if result is not None:
            rest = (clean[: found.start()] + clean[found.end() :]).strip()
            return result, " ".join(rest.split())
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
