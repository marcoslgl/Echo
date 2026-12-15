"""Direct commands: data and calculations at once, without the model.

/calendar, /reminders, /notes and /weather read the same data as the tools,
but the code draws it in tables: instant and exact. To change something (add,
delete...) the user still asks Echo.
"""

import re
from contextlib import suppress
from datetime import date

from rich.box import ROUNDED
from rich.panel import Panel
from rich.text import Text

from echo.commands import Context, command, table
from echo.config import DATA
from echo.dates import long_date, now, short_date, time_until
from echo.language import t
from echo.tools import (
    calculator,
    calendar,
    clipboard,
    conversions,
    notes,
    reminders,
    weather,
)


def _table(*columns: str):
    """A table with Echo's look and these columns."""
    result = table()
    for column in columns:
        result.add_column(column)
    return result


# ---------------------------------------------------------------- /calendar


@command("/calendar", options=calendar.PERIODOS)
def _calendar(ctx: Context, period: str) -> None:
    result = calendar.eventos_del_periodo(period)
    if result is None:
        ctx.console.error(t("calendar.unknown_period", period=period))
        ctx.console.info(t("calendar.try", periods=", ".join(calendar.PERIODOS)))
        return
    events, _start, end = result
    title = period or t("calendar.next_days", days=calendar.DIAS_POR_DEFECTO)

    if not events:
        ctx.console.info(t("calendar.empty", title=title))
        following = calendar.siguiente_evento_despues(end)
        if following:
            ctx.console.info(
                t("calendar.next", event=calendar.describir_evento(following))
            )
        return

    tbl = _table(t("calendar.day"), t("calendar.time"), t("calendar.what"))
    tbl.title = f"[title]{t('calendar.title', title=title)}[/]"
    for event in events:
        tbl.add_row(
            short_date(date.fromisoformat(event["fecha"])),
            event["hora"] or f"[muted]{t('calendar.all_day')}[/]",
            f"[text]{event['titulo']}[/]",
        )
    ctx.console.show(tbl)


# ---------------------------------------------------------------- /reminders


@command("/reminders")
def _reminders(ctx: Context, _argument: str) -> None:
    pending = reminders.pendientes()
    if not pending:
        ctx.console.info(t("reminders.none"))
        return
    tbl = _table(t("reminders.when"), t("reminders.left"), t("calendar.what"))
    tbl.title = f"[title]{t('reminders.title')}[/]"
    for moment, text in pending:
        tbl.add_row(
            f"{short_date(moment.date())} {moment:%H:%M}",
            f"[warning]{time_until(moment)}[/]",
            f"[text]{text}[/]",
        )
    ctx.console.show(tbl)


# ---------------------------------------------------------------- /notes


def _note_titles() -> list[str]:
    """To autocomplete /notes with the titles of the notes."""
    return [n["titulo"] for n in notes.todas_las_notas()]


@command("/notes", options=_note_titles)
def _notes(ctx: Context, title: str) -> None:
    if not title:
        every_note = notes.todas_las_notas()
        if not every_note:
            ctx.console.info(t("notes.none"))
            return
        tbl = _table(t("notes.note"), t("notes.content"), t("notes.changed"))
        tbl.title = f"[title]{t('notes.title')}[/]"
        for note in every_note:
            lines = note["lineas"]
            summary = " · ".join(lines[:3]) + (
                f" [muted](+{len(lines) - 3})[/]" if len(lines) > 3 else ""
            )
            tbl.add_row(
                f"[accent]{note['titulo']}[/]",
                f"[text]{summary or '[muted]' + t('notes.empty') + '[/]'}[/]",
                short_date(date.fromisoformat(note["modificada"])),
            )
        ctx.console.show(tbl)
        ctx.console.info(t("notes.see_one"))
        return

    found = notes.notas_con_titulo(title)
    if not found:
        ctx.console.error(t("notes.not_found", title=title))
        return
    for note in found:
        content = Text()
        for i, line in enumerate(note["lineas"]):
            if i:
                content.append("\n")
            content.append("• ", style="accent").append(line, style="text")
        if not note["lineas"]:
            content.append(f"({t('notes.empty')})", style="muted")
        ctx.console.show(
            Panel(
                content,
                box=ROUNDED,
                border_style=ctx.console.colors["border"],
                title=f"[title]{note['titulo']}[/]",
                title_align="left",
                padding=(0, 1),
            )
        )


# ---------------------------------------------------------------- /weather

# One icon per kind of weather. They are truly "wide" emojis (without the
# invisible modifier), so the table's columns don't get misaligned.
ICONS = [
    ((0,), "🌞"),
    ((1, 2, 3), "⛅"),
    ((45, 48), "🌁"),
    ((51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82), "☔"),
    ((71, 73, 75, 77, 85, 86), "⛄"),
    ((95, 96, 99), "⚡"),
]


def _icon(code: int) -> str:
    return next((icon for codes, icon in ICONS if code in codes), "⛅")


@command("/weather")
def _weather(ctx: Context, city: str) -> None:
    with ctx.console.thinking(t("weather.checking")):
        try:
            data = weather.pronostico(city, 3)
        except OSError:  # no internet, or Open-Meteo is down
            data = t("weather.offline")
    if isinstance(data, str):
        ctx.console.error(data)
        return

    current = data["actual"]
    code = current["weather_code"]
    feels_wind = t(
        "weather.feels_wind",
        feels=round(current["apparent_temperature"]),
        wind=round(current["wind_speed_10m"]),
    )
    ctx.console.show(
        f"\n  {_icon(code)}  [bold text]{data['lugar']}[/] [muted]{t('weather.now')}:[/] "
        f"[text]{weather.describir(code)}, [bold accent2]{round(current['temperature_2m'])}°[/][/] "
        f"[muted]({feels_wind})[/]"
    )

    daily = data["diario"]
    tbl = _table(
        t("calendar.day"),
        "",
        t("weather.sky"),
        t("weather.min"),
        t("weather.max"),
        t("weather.rain"),
    )
    for i, day in enumerate(daily["time"]):
        rain = daily["precipitation_probability_max"][i] or 0
        rain_color = "warning" if rain >= 50 else "muted"
        tbl.add_row(
            short_date(date.fromisoformat(day)),
            _icon(daily["weather_code"][i]),
            f"[text]{weather.describir(daily['weather_code'][i])}[/]",
            f"[accent]{round(daily['temperature_2m_min'][i])}°[/]",
            f"[accent2]{round(daily['temperature_2m_max'][i])}°[/]",
            f"[{rain_color}]{rain} %[/]",
        )
    ctx.console.show(tbl)


# ---------------------------------------------------------------- /calc and /convert


@command("/calc")
def _calc(ctx: Context, expression: str) -> None:
    if not expression:
        ctx.console.info(t("calc.usage"))
        return
    result = calculator.calcular_texto(expression)
    if " = " not in result:  # it couldn't be calculated: it's an error message
        ctx.console.error(result)
        return
    calculation, value = result.rsplit(" = ", 1)
    ctx.console.show(f"  [text]{calculation}[/] [muted]=[/] [bold accent2]{value}[/]")


# "3 millas a km", "100 F en C", "50 usd to eur", "3 miles in km"
_CONVERSION = re.compile(
    r"^\s*([\d.,]+)\s*(.+?)\s+(?:a|en|to|in)\s+(.+?)\s*$", re.IGNORECASE
)


@command("/convert")
def _convert(ctx: Context, text: str) -> None:
    parts = _CONVERSION.match(text)
    if not parts:
        ctx.console.info(t("convert.usage"))
        return
    amount, source, target = parts.groups()
    # Currencies take a moment (internet).
    with ctx.console.thinking(t("convert.converting")):
        result = conversions.convertir(amount, source, target)
    if " = " not in result:
        ctx.console.error(result)
        return
    origin, destination = result.split(" = ", 1)
    destination, _, note = destination.partition(" (")
    ctx.console.show(f"  [text]{origin}[/] [muted]=[/] [bold accent2]{destination}[/]")
    if note:
        ctx.console.info(f"  ({note}")


# ---------------------------------------------------------------- /copy


@command("/copy")
def _copy(ctx: Context, _argument: str) -> None:
    # The last answer with text (turns with tools also keep the model's empty
    # messages asking for the tool).
    last = next(
        (
            m["content"]
            for m in reversed(ctx.brain.historial)
            if m["role"] == "assistant" and (m["content"] or "").strip()
        ),
        None,
    )
    if last is None:
        ctx.console.info(t("copy.nothing"))
        return
    try:
        clipboard.copiar(last.strip())
    except clipboard.ErrorPortapapeles as error:
        ctx.console.error(t("copy.failed", error=error))
        return
    ctx.console.success(t("copy.done", count=len(last.strip())))


# ---------------------------------------------------------------- /morning


def _weather_line() -> str:
    """'🌞 Madrid: despejado, 19° ahora · hoy 6°–18° · lluvia 10 %'."""
    try:
        data = weather.pronostico("", 3)
    except OSError:  # no internet: the rest of the summary still shows
        return f"[muted]{t('morning.no_weather')}[/]"
    if isinstance(data, str):
        return f"[muted]{data}[/]"
    current, daily = data["actual"], data["diario"]
    rain = daily["precipitation_probability_max"][0] or 0
    rain_color = "warning" if rain >= 50 else "muted"
    return (
        f"{_icon(current['weather_code'])}  [bold text]{data['lugar']}[/]: "
        f"[text]{weather.describir(current['weather_code'])}, "
        f"[bold accent2]{round(current['temperature_2m'])}°[/] {t('weather.now')}[/] [muted]·[/] "
        f"[text]{t('date.today')} [accent]{round(daily['temperature_2m_min'][0])}°[/]–"
        f"[accent2]{round(daily['temperature_2m_max'][0])}°[/][/] [muted]·[/] "
        f"[{rain_color}]{t('morning.rain', rain=rain)}[/]"
    )


def _calendar_lines(period: str) -> list[str]:
    """The events of 'hoy' or 'mañana', one line each."""
    events, _start, _end = calendar.eventos_del_periodo(period)
    all_day = t("calendar.all_day")
    # Fixed width, so "todo el día" doesn't misalign the times.
    width = max(len(all_day), 5)
    return [
        f"  [accent]{(e['hora'] or all_day):<{width}}[/]  [text]{e['titulo']}[/]"
        for e in events
    ]


def daily_summary(name: str = "") -> tuple[str, str]:
    """(title, text) of /morning: today's weather, calendar and reminders, and
    tomorrow."""
    moment = now()
    parts = [_weather_line(), ""]

    parts.append(f"[title]{t('morning.calendar_today')}[/]")
    calendar_today = _calendar_lines("hoy")
    if calendar_today:
        parts += calendar_today
    else:
        parts.append(f"  [muted]{t('morning.nothing')}[/]")
        following = calendar.siguiente_evento_despues(moment.date())
        if following:
            event = calendar.describir_evento(following)
            parts.append(f"  [muted]{t('calendar.next', event=event)}[/]")

    parts += ["", f"[title]{t('morning.reminders_today')}[/]"]
    today_reminders = [
        (m, text) for m, text in reminders.pendientes() if m.date() == moment.date()
    ]
    if today_reminders:
        parts += [
            f"  [accent]{m:%H:%M}{'':<6}[/]  [text]{text}[/] [warning]({time_until(m)})[/]"
            for m, text in today_reminders
        ]
    else:
        parts.append(f"  [muted]{t('morning.none')}[/]")

    tomorrow = _calendar_lines("mañana")
    if tomorrow:
        parts += ["", f"[title]{t('morning.tomorrow')}[/]", *tomorrow]

    if name and moment.hour < 14:
        greeting = t("morning.greeting", name=name)
    else:
        greeting = t("morning.your_day")
    return f"☀ {greeting} · {long_date(moment.date())}", "\n".join(parts)


# The day the summary was last shown (so it isn't repeated when opening Echo).
LAST_SUMMARY = DATA / "last_morning.txt"


def summary_due(config: dict) -> bool:
    """Should /morning show when Echo opens? In the morning, once a day."""
    settings = config.get("morning", {})
    if not settings.get("on_open", True) or now().hour >= settings.get("until", 13):
        return False
    try:
        return (
            LAST_SUMMARY.read_text(encoding="utf-8").strip() != now().date().isoformat()
        )
    except OSError:
        return True  # it has never been shown


@command("/morning")
def _morning(ctx: Context, _argument: str) -> None:
    # Asked for by hand in the morning: it won't show again when reopening Echo.
    with suppress(OSError):
        LAST_SUMMARY.parent.mkdir(exist_ok=True)
        LAST_SUMMARY.write_text(now().date().isoformat(), encoding="utf-8")
    name = ctx.config.get("user", {}).get("name", "")
    with ctx.console.thinking(t("morning.preparing")):
        title, text = daily_summary(name)
    ctx.console.show(
        Panel(
            text,
            box=ROUNDED,
            border_style=ctx.console.colors["border"],
            title=f"[title]{title}[/]",
            title_align="left",
            padding=(1, 2),
        )
    )
