"""Conversiones de unidades y de monedas, hechas por código (exactas).

- Unidades: cada una se guarda como "cuánto vale en la unidad base de su
  tipo" (metros, kilos, litros...). Para convertir se pasa a la base y de ahí
  a la otra: 3 millas -> 4828,032 m -> 4,828032 km.
- La temperatura va aparte: no es multiplicar (°F = °C × 9/5 + 32).
- Monedas: tipos de cambio del Banco Central Europeo con Frankfurter
  (https://frankfurter.dev), gratis y sin clave. Solo se envían los códigos
  de las monedas (EUR, USD...), nada más.
"""

import json
import urllib.error
import urllib.request

from echo.dates import MONTHS, strip_accents
from echo.tools import herramienta
from echo.tools.calculator import formatear

# tipo -> {unidad: cuánto vale en la unidad base}. Primero el nombre con el
# que se muestra; los demás nombres posibles van en ALIAS.
UNIDADES = {
    "longitud": {  # base: metro
        "mm": 0.001,
        "cm": 0.01,
        "dm": 0.1,
        "m": 1,
        "km": 1000,
        "pulgadas": 0.0254,
        "pies": 0.3048,
        "yardas": 0.9144,
        "millas": 1609.344,
        "millas náuticas": 1852,
    },
    "masa": {  # base: kilo
        "mg": 1e-6,
        "g": 0.001,
        "kg": 1,
        "toneladas": 1000,
        "onzas": 0.028349523125,
        "libras": 0.45359237,
    },
    "volumen": {  # base: litro
        "ml": 0.001,
        "cl": 0.01,
        "dl": 0.1,
        "l": 1,
        "m³": 1000,
        "cucharaditas": 0.005,
        "cucharadas": 0.015,
        "tazas": 0.24,
        "onzas líquidas": 0.0295735295625,
        "pintas": 0.473176473,
        "galones": 3.785411784,
    },
    "tiempo": {  # base: segundo
        "ms": 0.001,
        "s": 1,
        "min": 60,
        "h": 3600,
        "días": 86400,
        "semanas": 604800,
        "meses": 2629746,
        "años": 31556952,
    },
    "velocidad": {  # base: metro por segundo
        "m/s": 1,
        "km/h": 1 / 3.6,
        "mph": 0.44704,
        "nudos": 1852 / 3600,
    },
    "superficie": {  # base: metro cuadrado
        "cm²": 1e-4,
        "m²": 1,
        "km²": 1e6,
        "hectáreas": 1e4,
        "acres": 4046.8564224,
        "pies²": 0.09290304,
    },
    "datos": {  # base: byte. KB = 1000 bytes; KiB = 1024 (lo que muestra Windows)
        "bits": 1 / 8,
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
    "energía": {  # base: julio
        "J": 1,
        "kJ": 1000,
        "cal": 4.184,
        "kcal": 4184,
        "Wh": 3600,
        "kWh": 3.6e6,
    },
}

# Otros nombres para las mismas unidades (sin tildes, en minúscula, singular).
ALIAS = {
    "milimetro": "mm",
    "centimetro": "cm",
    "decimetro": "dm",
    "metro": "m",
    "kilometro": "km",
    "pulgada": "pulgadas",
    "in": "pulgadas",
    "pie": "pies",
    "ft": "pies",
    "yarda": "yardas",
    "milla": "millas",
    "mi": "millas",
    "milla nautica": "millas náuticas",
    "miligramo": "mg",
    "gramo": "g",
    "kilo": "kg",
    "kilogramo": "kg",
    "tonelada": "toneladas",
    "t": "toneladas",
    "onza": "onzas",
    "oz": "onzas",
    "libra": "libras",
    "lb": "libras",
    "mililitro": "ml",
    "centilitro": "cl",
    "decilitro": "dl",
    "litro": "l",
    "metro cubico": "m³",
    "m3": "m³",
    "centimetro cubico": "ml",
    "cc": "ml",
    "cucharadita": "cucharaditas",
    "cucharada": "cucharadas",
    "taza": "tazas",
    "onza liquida": "onzas líquidas",
    "pinta": "pintas",
    "galon": "galones",
    "milisegundo": "ms",
    "segundo": "s",
    "seg": "s",
    "minuto": "min",
    "hora": "h",
    "dia": "días",
    "semana": "semanas",
    "mes": "meses",
    "ano": "años",
    "kilometro por hora": "km/h",
    "kmh": "km/h",
    "metro por segundo": "m/s",
    "milla por hora": "mph",
    "nudo": "nudos",
    "centimetro cuadrado": "cm²",
    "cm2": "cm²",
    "metro cuadrado": "m²",
    "m2": "m²",
    "kilometro cuadrado": "km²",
    "km2": "km²",
    "hectarea": "hectáreas",
    "ha": "hectáreas",
    "acre": "acres",
    "pie cuadrado": "pies²",
    "ft2": "pies²",
    "bit": "bits",
    "byte": "B",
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
}

# Temperatura: a y desde grados Celsius.
TEMPERATURAS = {
    "°C": (lambda c: c, lambda c: c),
    "°F": (lambda f: (f - 32) * 5 / 9, lambda c: c * 9 / 5 + 32),
    "K": (lambda k: k - 273.15, lambda c: c + 273.15),
}
ALIAS_TEMPERATURA = {
    "c": "°C",
    "°c": "°C",
    "ºc": "°C",
    "celsius": "°C",
    "grado": "°C",
    "grados": "°C",
    "centigrado": "°C",
    "grados celsius": "°C",
    "f": "°F",
    "°f": "°F",
    "ºf": "°F",
    "fahrenheit": "°F",
    "grados fahrenheit": "°F",
    "k": "K",
    "kelvin": "K",
}

# Monedas que da Frankfurter (las más habituales; vale también el código ISO).
MONEDAS = {
    "euro": "EUR",
    "dolar": "USD",
    "dolar estadounidense": "USD",
    "libra esterlina": "GBP",
    "yen": "JPY",
    "franco suizo": "CHF",
    "peso mexicano": "MXN",
    "real": "BRL",
    "yuan": "CNY",
    "dolar canadiense": "CAD",
    "dolar australiano": "AUD",
    "corona sueca": "SEK",
    "corona noruega": "NOK",
    "corona danesa": "DKK",
    "zloty": "PLN",
    "rupia india": "INR",
    "won": "KRW",
    "lira turca": "TRY",
    "€": "EUR",
    "$": "USD",
    "£": "GBP",
}
URL_CAMBIO = "https://api.frankfurter.dev/v1/latest"


def _normalizar(texto: str) -> str:
    return " ".join(strip_accents((texto or "").strip().lower()).rstrip(".").split())


def _singular(texto: str) -> str:
    """'millas nauticas' -> 'milla nautica', 'meses' -> 'mes' (aproximado)."""
    palabras = []
    for palabra in texto.split():
        if palabra.endswith("es") and len(palabra) > 4 and palabra[-3] not in "aeiou":
            palabra = palabra[:-2]  # meses -> mes, galones -> galon
        elif palabra.endswith("s") and len(palabra) > 3:
            palabra = palabra[:-1]  # millas -> milla
        palabras.append(palabra)
    return " ".join(palabras)


def _indice_de_unidades() -> dict[str, tuple[str, str]]:
    """Todos los nombres posibles -> (tipo, unidad). Se calcula una vez."""
    indice = {}
    for tipo, unidades in UNIDADES.items():
        for unidad in unidades:
            nombre = _normalizar(unidad)
            indice[nombre] = indice[_singular(nombre)] = (tipo, unidad)
    for alias, unidad in ALIAS.items():
        tipo = next(t for t, unidades in UNIDADES.items() if unidad in unidades)
        indice[alias] = (tipo, unidad)
    return indice


def _buscar_unidad(nombre: str) -> tuple[str, str] | None:
    """'kilómetros' -> ('longitud', 'km'). None si no la conoce."""
    texto = _normalizar(nombre)
    return INDICE.get(texto) or INDICE.get(_singular(texto))


def _buscar_temperatura(nombre: str) -> str | None:
    texto = _normalizar(nombre)
    return ALIAS_TEMPERATURA.get(texto) or ALIAS_TEMPERATURA.get(_singular(texto))


def _buscar_moneda(nombre: str) -> str | None:
    texto = _normalizar(nombre)
    if len(texto) == 3 and texto.isalpha() and texto not in ALIAS:
        return texto.upper()  # código ISO: "usd", "eur"...
    return MONEDAS.get(texto) or MONEDAS.get(_singular(texto))


INDICE = _indice_de_unidades()
# Singulares que la regla de quitar la "s" no saca bien.
SINGULARES = {
    "galones": "galón",
    "meses": "mes",
    "pies": "pie",
    "millas náuticas": "milla náutica",
    "onzas líquidas": "onza líquida",
    "bits": "bit",
}


def _con_cantidad(valor: float, unidad: str) -> str:
    """'1 año', '2 años', '1 galón': en singular si la cantidad es 1."""
    if valor == 1 and unidad.endswith("s"):
        unidad = SINGULARES.get(unidad) or _singular(unidad)
    return f"{formatear(valor)} {unidad}"


def _numero(cantidad) -> float:
    """El modelo a veces manda la cantidad como texto ("3,5")."""
    return float(str(cantidad).replace(",", "."))


def _convertir_moneda(cantidad: float, de: str, a: str) -> str:
    """Pide el cambio a Frankfurter y convierte."""
    # Frankfurter rechaza (error 403) las peticiones que se presentan como
    # "Python-urllib", que es lo que manda Python por defecto: nos presentamos.
    peticion = urllib.request.Request(
        f"{URL_CAMBIO}?base={de}&symbols={a}", headers={"User-Agent": "Echo"}
    )
    try:
        with urllib.request.urlopen(peticion, timeout=10) as respuesta:
            datos = json.load(respuesta)
    except urllib.error.HTTPError:  # el servicio responde, pero no conoce la moneda
        return f"No tengo el cambio de {de} a {a}: ¿existe esa moneda?"
    except OSError:  # no hay conexión
        return "No puedo consultar el tipo de cambio ahora (¿hay internet?)."
    tipo = datos.get("rates", {}).get(a)
    if tipo is None:
        return f"No tengo el cambio de {de} a {a}."
    anio, mes, dia = (int(x) for x in datos["date"].split("-"))
    resultado = f"{cantidad * tipo:.2f}".replace(".", ",")
    return (
        f"{formatear(cantidad)} {de} = {resultado} {a} "
        f"(cambio del Banco Central Europeo del {dia} de {MONTHS['es'][mes - 1]} de {anio}: "
        f"1 {de} = {formatear(round(tipo, 6))} {a})."
    )


@herramienta
def convertir(cantidad: float = 1, de: str = "", a: str = "") -> str:
    """Convierte unidades (longitud, peso, volumen, tiempo, velocidad, superficie, datos, energía, temperatura) o monedas con el cambio del día. Úsala SIEMPRE para convertir; no lo calcules de cabeza.

    Args:
        cantidad: El número a convertir, p. ej. 3 o 2.5.
        de: Unidad o moneda de origen tal cual la dicen: "millas", "kg", "grados fahrenheit", "dólares", "USD"...
        a: Unidad o moneda de destino: "km", "libras", "celsius", "euros", "EUR"...
    """
    try:
        valor = _numero(cantidad)
    except ValueError:
        return f"La cantidad '{cantidad}' no es un número."

    # Temperatura
    t_de, t_a = _buscar_temperatura(de), _buscar_temperatura(a)
    if t_de and t_a:
        a_celsius, _ = TEMPERATURAS[t_de]
        _, desde_celsius = TEMPERATURAS[t_a]
        resultado = round(desde_celsius(a_celsius(valor)), 2)
        return f"{formatear(valor)} {t_de} = {formatear(resultado)} {t_a}"

    # Unidades normales
    u_de, u_a = _buscar_unidad(de), _buscar_unidad(a)
    if u_de and u_a:
        (tipo_de, unidad_de), (tipo_a, unidad_a) = u_de, u_a
        if tipo_de != tipo_a:
            return (
                f"No se puede pasar de {unidad_de} ({tipo_de}) a {unidad_a} ({tipo_a})."
            )
        base = valor * UNIDADES[tipo_de][unidad_de]
        resultado = base / UNIDADES[tipo_a][unidad_a]
        return f"{_con_cantidad(valor, unidad_de)} = {_con_cantidad(round(resultado, 6), unidad_a)}"

    # Monedas
    m_de, m_a = _buscar_moneda(de), _buscar_moneda(a)
    if m_de and m_a:
        return _convertir_moneda(valor, m_de, m_a)

    desconocida = de if not (t_de or u_de or m_de) else a
    return f"No conozco la unidad o moneda '{desconocida}'."
