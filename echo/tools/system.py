"""System tools: time, date and the computer's state."""

from datetime import datetime

import psutil

from echo.dates import month_name, weekday_name
from echo.language import t
from echo.tools import tool


def today_text() -> str:
    """Today's date in Echo's language, e.g. "Hoy es viernes, 2 de octubre de
    2026" or "Today is Friday, 2 October 2026" (day/month, as in Spain and the UK).

    Not a tool: get_date_time and the brain's system prompt use it.
    """
    this_day = datetime.now().astimezone()  # local time, with time zone
    return t(
        "date.today_is",
        weekday=weekday_name(this_day),
        day=this_day.day,
        month=month_name(this_day.month),
        year=this_day.year,
    )


@tool
def get_date_time() -> str:
    """Returns the current date and time. Always use it when asked what time it is, what day it is today or the date."""
    moment = datetime.now().astimezone()
    return t("system.date_time", date=today_text(), time=f"{moment:%H:%M}")


@tool
def computer_status() -> str:
    """Returns the computer's CPU use, RAM use and battery. Use it when asked how the computer is doing, whether it's busy or how much battery is left."""
    # The CPU is measured for half a second to get a reliable value.
    cpu = psutil.cpu_percent(interval=0.5)

    ram = psutil.virtual_memory()
    gb = 1024**3
    text = t(
        "system.usage",
        cpu=f"{cpu:.0f}",
        used=f"{ram.used / gb:.1f}",
        total=f"{ram.total / gb:.1f}",
        percent=f"{ram.percent:.0f}",
    )

    battery = psutil.sensors_battery()
    if battery is None:
        return f"{text} {t('system.no_battery')}"
    plugged = t("system.plugged" if battery.power_plugged else "system.unplugged")
    return f"{text} {t('system.battery', percent=f'{battery.percent:.0f}', plugged=plugged)}"
