"""Unit and currency conversions, done by code (exact).

- Units: each one is stored as "how much it's worth in its kind's base unit"
  (metres, kilos, litres...). To convert, it goes to the base and from there
  to the other: 3 miles -> 4828.032 m -> 4.828032 km.
- Temperature is apart: it isn't a multiplication (°F = °C × 9/5 + 32).
- Currencies: European Central Bank exchange rates with Frankfurter
  (https://frankfurter.dev), free and without a key. Only the currency codes
  (EUR, USD...) are sent, nothing else.
"""

import json
import urllib.error
import urllib.request
from datetime import date

from echo.dates import long_date, strip_accents
from echo.language import LANGUAGES, current, t
from echo.tools import tool
from echo.tools.calculator import format_number

# kind -> {unit: how much it's worth in the base unit}.
UNITS = {
    "length": {  # base: metre
        "mm": 0.001,
        "cm": 0.01,
        "dm": 0.1,
        "m": 1,
        "km": 1000,
        "in": 0.0254,
        "ft": 0.3048,
        "yd": 0.9144,
        "mi": 1609.344,
        "nmi": 1852,
    },
    "mass": {  # base: kilo
        "mg": 1e-6,
        "g": 0.001,
        "kg": 1,
        "t": 1000,
        "oz": 0.028349523125,
        "lb": 0.45359237,
    },
    "volume": {  # base: litre
        "ml": 0.001,
        "cl": 0.01,
        "dl": 0.1,
        "l": 1,
        "m³": 1000,
        "tsp": 0.005,
        "tbsp": 0.015,
        "cup": 0.24,
        "fl oz": 0.0295735295625,
        "pt": 0.473176473,
        "gal": 3.785411784,
    },
    "time": {  # base: second
        "ms": 0.001,
        "s": 1,
        "min": 60,
        "h": 3600,
        "day": 86400,
        "week": 604800,
        "month": 2629746,
        "year": 31556952,
    },
    "speed": {  # base: metre per second
        "m/s": 1,
        "km/h": 1 / 3.6,
        "mph": 0.44704,
        "knot": 1852 / 3600,
    },
    "area": {  # base: square metre
        "cm²": 1e-4,
        "m²": 1,
        "km²": 1e6,
        "ha": 1e4,
        "acre": 4046.8564224,
        "ft²": 0.09290304,
    },
    "data": {  # base: byte. KB = 1000 bytes; KiB = 1024 (what Windows shows)
        "bit": 1 / 8,
        "B": 1,
        "KB": 1e3,
        "MB": 1e6,
        "GB": 1e9,
        "TB": 1e12,
        "KiB": 1024,
        "MiB": 1024**2,
        "GiB": 1024**3,
        "TiB": 1024**4,
    },
    "energy": {  # base: joule
        "J": 1,
        "kJ": 1000,
        "cal": 4.184,
        "kcal": 4184,
        "Wh": 3600,
        "kWh": 3.6e6,
    },
}

# How the units with a name are shown, in each language: (one, several).
# The rest are shown with their symbol ("km", "kg"...).
UNIT_NAMES = {
    "es": {
        "in": ("pulgada", "pulgadas"),
        "ft": ("pie", "pies"),
        "yd": ("yarda", "yardas"),
        "mi": ("milla", "millas"),
        "nmi": ("milla náutica", "millas náuticas"),
        "t": ("tonelada", "toneladas"),
        "oz": ("onza", "onzas"),
        "lb": ("libra", "libras"),
        "tsp": ("cucharadita", "cucharaditas"),
        "tbsp": ("cucharada", "cucharadas"),
        "cup": ("taza", "tazas"),
        "fl oz": ("onza líquida", "onzas líquidas"),
        "pt": ("pinta", "pintas"),
        "gal": ("galón", "galones"),
        "day": ("día", "días"),
        "week": ("semana", "semanas"),
        "month": ("mes", "meses"),
        "year": ("año", "años"),
        "knot": ("nudo", "nudos"),
        "ha": ("hectárea", "hectáreas"),
        "acre": ("acre", "acres"),
        "ft²": ("pie²", "pies²"),
        "bit": ("bit", "bits"),
    },
    "en": {
        "in": ("inch", "inches"),
        "ft": ("foot", "feet"),
        "yd": ("yard", "yards"),
        "mi": ("mile", "miles"),
        "nmi": ("nautical mile", "nautical miles"),
        "t": ("tonne", "tonnes"),
        "oz": ("ounce", "ounces"),
        "lb": ("pound", "pounds"),
        "tsp": ("teaspoon", "teaspoons"),
        "tbsp": ("tablespoon", "tablespoons"),
        "cup": ("cup", "cups"),
        "fl oz": ("fluid ounce", "fluid ounces"),
        "pt": ("pint", "pints"),
        "gal": ("gallon", "gallons"),
        "day": ("day", "days"),
        "week": ("week", "weeks"),
        "month": ("month", "months"),
        "year": ("year", "years"),
        "knot": ("knot", "knots"),
        "ha": ("hectare", "hectares"),
        "acre": ("acre", "acres"),
        "ft²": ("square foot", "square feet"),
        "bit": ("bit", "bits"),
    },
}

# Other names for the same units (without accents, lowercase), in both languages.
# The names of UNIT_NAMES are added by themselves.
ALIASES = {
    # Spanish
    "milimetro": "mm",
    "centimetro": "cm",
    "decimetro": "dm",
    "metro": "m",
    "kilometro": "km",
    "miligramo": "mg",
    "gramo": "g",
    "kilo": "kg",
    "kilogramo": "kg",
    "mililitro": "ml",
    "centilitro": "cl",
    "decilitro": "dl",
    "litro": "l",
    "metro cubico": "m³",
    "centimetro cubico": "ml",
    "milisegundo": "ms",
    "segundo": "s",
    "seg": "s",
    "minuto": "min",
    "hora": "h",
    "kilometro por hora": "km/h",
    "metro por segundo": "m/s",
    "milla por hora": "mph",
    "centimetro cuadrado": "cm²",
    "metro cuadrado": "m²",
    "kilometro cuadrado": "km²",
    "pie cuadrado": "ft²",
    "kilobyte": "KB",
    "megabyte": "MB",
    "gigabyte": "GB",
    "terabyte": "TB",
    "gigas": "GB",
    "megas": "MB",
    "julio": "J",
    "kilojulio": "kJ",
    "caloria": "cal",
    "kilocaloria": "kcal",
    "kilovatio hora": "kWh",
    "vatio hora": "Wh",
    "ano": "year",
    # English
    "millimetre": "mm",
    "millimeter": "mm",
    "centimetre": "cm",
    "centimeter": "cm",
    "metre": "m",
    "meter": "m",
    "kilometre": "km",
    "kilometer": "km",
    "milligram": "mg",
    "gram": "g",
    "kilogram": "kg",
    "ton": "t",
    "millilitre": "ml",
    "milliliter": "ml",
    "litre": "l",
    "liter": "l",
    "cubic metre": "m³",
    "cubic meter": "m³",
    "millisecond": "ms",
    "second": "s",
    "sec": "s",
    "minute": "min",
    "hour": "h",
    "kilometre per hour": "km/h",
    "kilometer per hour": "km/h",
    "mile per hour": "mph",
    "metre per second": "m/s",
    "square metre": "m²",
    "square meter": "m²",
    "square kilometre": "km²",
    "square kilometer": "km²",
    "byte": "B",
    "joule": "J",
    "kilojoule": "kJ",
    "calorie": "cal",
    "kilocalorie": "kcal",
    "kilowatt hour": "kWh",
    "watt hour": "Wh",
    # symbols written differently
    "m3": "m³",
    "cc": "ml",
    "kmh": "km/h",
    "cm2": "cm²",
    "m2": "m²",
    "km2": "km²",
    "ft2": "ft²",
    "pies2": "ft²",
    "feet": "ft",
    "foot": "ft",
}

# Temperature: to and from degrees Celsius.
TEMPERATURES = {
    "°C": (lambda c: c, lambda c: c),
    "°F": (lambda f: (f - 32) * 5 / 9, lambda c: c * 9 / 5 + 32),
    "K": (lambda k: k - 273.15, lambda c: c + 273.15),
}
TEMPERATURE_ALIASES = {
    "c": "°C",
    "°c": "°C",
    "ºc": "°C",
    "celsius": "°C",
    "grado": "°C",
    "grados": "°C",
    "centigrado": "°C",
    "grados celsius": "°C",
    "degree": "°C",
    "degrees": "°C",
    "degrees celsius": "°C",
    "centigrade": "°C",
    "f": "°F",
    "°f": "°F",
    "ºf": "°F",
    "fahrenheit": "°F",
    "grados fahrenheit": "°F",
    "degrees fahrenheit": "°F",
    "k": "K",
    "kelvin": "K",
}

# Currencies Frankfurter gives (the most common ones; the ISO code is valid too).
CURRENCIES = {
    "euro": "EUR",
    "dolar": "USD",
    "dolar estadounidense": "USD",
    "dollar": "USD",
    "us dollar": "USD",
    "libra esterlina": "GBP",
    "pound sterling": "GBP",
    "yen": "JPY",
    "franco suizo": "CHF",
    "swiss franc": "CHF",
    "peso mexicano": "MXN",
    "mexican peso": "MXN",
    "real": "BRL",
    "yuan": "CNY",
    "dolar canadiense": "CAD",
    "canadian dollar": "CAD",
    "dolar australiano": "AUD",
    "australian dollar": "AUD",
    "corona sueca": "SEK",
    "swedish krona": "SEK",
    "corona noruega": "NOK",
    "norwegian krone": "NOK",
    "corona danesa": "DKK",
    "danish krone": "DKK",
    "zloty": "PLN",
    "rupia india": "INR",
    "indian rupee": "INR",
    "won": "KRW",
    "lira turca": "TRY",
    "turkish lira": "TRY",
    "€": "EUR",
    "$": "USD",
    "£": "GBP",
}

EXCHANGE_URL = "https://api.frankfurter.dev/v1/latest"


def _normalize(text: str) -> str:
    return " ".join(strip_accents((text or "").strip().lower()).rstrip(".").split())


def _singular(text: str) -> str:
    """'millas nauticas' -> 'milla nautica', 'meses' -> 'mes' (approximate)."""
    words = []
    for word in text.split():
        if word.endswith("es") and len(word) > 4 and word[-3] not in "aeiou":
            word = word[:-2]  # meses -> mes, galones -> galon
        elif word.endswith("s") and len(word) > 3:
            word = word[:-1]  # millas -> milla
        words.append(word)
    return " ".join(words)


def _unit_index() -> dict[str, tuple[str, str]]:
    """Every possible name -> (kind, unit). Calculated once."""
    kind_of = {unit: kind for kind, units in UNITS.items() for unit in units}
    index = {}
    for unit, kind in kind_of.items():
        name = _normalize(unit)
        index[name] = index[_singular(name)] = (kind, unit)
    for code in LANGUAGES:
        for unit, names in UNIT_NAMES[code].items():
            for name in names:
                index[_normalize(name)] = (kind_of[unit], unit)
    for alias, unit in ALIASES.items():
        index[alias] = (kind_of[unit], unit)
    return index


INDEX = _unit_index()


def _find_unit(name: str) -> tuple[str, str] | None:
    """'kilómetros' -> ('length', 'km'). None if it doesn't know it."""
    text = _normalize(name)
    return INDEX.get(text) or INDEX.get(_singular(text))


def _find_temperature(name: str) -> str | None:
    text = _normalize(name)
    return TEMPERATURE_ALIASES.get(text) or TEMPERATURE_ALIASES.get(_singular(text))


def _find_currency(name: str) -> str | None:
    text = _normalize(name)
    if len(text) == 3 and text.isalpha() and text not in INDEX:
        return text.upper()  # ISO code: "usd", "eur"...
    return CURRENCIES.get(text) or CURRENCIES.get(_singular(text))


def _with_amount(value: float, unit: str) -> str:
    """'1 año', '2 años', '1 galón' / '1 mile', '2 miles': singular if the amount is 1."""
    names = UNIT_NAMES[current()].get(unit)
    if names:
        unit = names[0] if value == 1 else names[1]
    return f"{format_number(value)} {unit}"


def _number(amount) -> float:
    """The model sometimes sends the amount as text ("3,5")."""
    return float(str(amount).replace(",", "."))


def _convert_currency(amount: float, source: str, target: str) -> str:
    """Asks Frankfurter for the exchange rate and converts."""
    # Frankfurter rejects (403 error) requests that introduce themselves as
    # "Python-urllib", which is what Python sends by default: Echo introduces itself.
    request = urllib.request.Request(
        f"{EXCHANGE_URL}?base={source}&symbols={target}", headers={"User-Agent": "Echo"}
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = json.load(response)
    except urllib.error.HTTPError:  # the service answers, but doesn't know the currency
        return t("conversions.unknown_currency", source=source, target=target)
    except OSError:  # no connection
        return t("conversions.offline")
    rate = data.get("rates", {}).get(target)
    if rate is None:
        return t("conversions.no_rate", source=source, target=target)
    result = format_number(round(amount * rate, 2))
    return t(
        "conversions.currency",
        amount=format_number(amount),
        source=source,
        result=result,
        target=target,
        date=long_date(date.fromisoformat(data["date"])),
        rate=format_number(round(rate, 6)),
    )


def convert_text(amount: float = 1, source: str = "", target: str = "") -> str:
    """'3 millas = 4,828032 km', or a text with the problem. /convert uses it too."""
    try:
        value = _number(amount)
    except ValueError:
        return t("conversions.not_a_number", amount=amount)

    # Temperature
    temp_from, temp_to = _find_temperature(source), _find_temperature(target)
    if temp_from and temp_to:
        to_celsius, _ = TEMPERATURES[temp_from]
        _, from_celsius = TEMPERATURES[temp_to]
        result = round(from_celsius(to_celsius(value)), 2)
        return f"{format_number(value)} {temp_from} = {format_number(result)} {temp_to}"

    # Normal units
    unit_from, unit_to = _find_unit(source), _find_unit(target)
    if unit_from and unit_to:
        (kind_from, name_from), (kind_to, name_to) = unit_from, unit_to
        if kind_from != kind_to:
            return t(
                "conversions.different_kinds",
                source=name_from,
                source_kind=t(f"conversions.kind_{kind_from}"),
                target=name_to,
                target_kind=t(f"conversions.kind_{kind_to}"),
            )
        base = value * UNITS[kind_from][name_from]
        result = base / UNITS[kind_to][name_to]
        return f"{_with_amount(value, name_from)} = {_with_amount(round(result, 6), name_to)}"

    # Currencies
    currency_from, currency_to = _find_currency(source), _find_currency(target)
    if currency_from and currency_to:
        return _convert_currency(value, currency_from, currency_to)

    unknown = source if not (temp_from or unit_from or currency_from) else target
    return t("conversions.unknown_unit", unit=unknown)


@tool
def convert(amount: float = 1, source: str = "", target: str = "") -> str:
    """Converts units (length, weight, volume, time, speed, area, data, energy, temperature) or currencies with today's exchange rate. ALWAYS use it to convert; don't calculate it in your head.

    Args:
        amount: The number to convert, e.g. 3 or 2.5.
        source: The unit or currency to convert from, as they say it: "miles", "kg", "degrees fahrenheit", "dollars", "USD"...
        target: The unit or currency to convert to: "km", "pounds", "celsius", "euros", "EUR"...
    """
    return convert_text(amount, source, target)
