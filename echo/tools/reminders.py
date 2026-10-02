"""Temporizadores y recordatorios.

Un temporizador es un recordatorio "dentro de X minutos", así que los dos usan
el mismo sistema:
- Se guardan en data/recordatorios.json (no se sube a git), así sobreviven
  aunque cierre Echo. Si tocaba avisar con Echo cerrado, avisa al abrirlo.
- Un hilo en segundo plano (un "mini programa" que corre a la vez que el chat)
  mira cada segundo si toca avisar y llama a la función de aviso que le da
  main.py (mensaje en el chat + sonido + notificación de Windows).
"""

import json
import threading
from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from echo.config import RAIZ
from echo.tools import herramienta, requiere_confirmacion
from echo.tools.system import DIAS, MESES

ARCHIVO = RAIZ / "data" / "recordatorios.json"

# Lista de recordatorios: {"id": 1, "texto": "...", "cuando": "2026-10-03T10:00:00"}
# El candado (Lock) evita que el hilo de avisos y el chat la toquen a la vez.
_candado = threading.Lock()
_recordatorios: list[dict] = []


# ---------------------------------------------------------------- guardar y cargar


def _ahora() -> datetime:
    """La hora actual, con la zona horaria del ordenador (tiene en cuenta el
    cambio de hora de verano)."""
    return datetime.now().astimezone()


def _cargar() -> None:
    global _recordatorios
    if ARCHIVO.exists():
        _recordatorios = json.loads(ARCHIVO.read_text(encoding="utf-8"))


def _guardar() -> None:
    ARCHIVO.parent.mkdir(exist_ok=True)
    ARCHIVO.write_text(
        json.dumps(_recordatorios, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def _cuando(recordatorio: dict) -> datetime:
    return datetime.fromisoformat(recordatorio["cuando"])


def _describir_momento(momento: datetime) -> str:
    """'hoy a las 18:30' / 'mañana a las 10:00' / 'el lunes 5 de octubre a las 9:00'."""
    hoy = _ahora().date()
    hora = f"a las {momento:%H:%M}"
    if momento.date() == hoy:
        return f"hoy {hora}"
    if momento.date() == hoy + timedelta(days=1):
        return f"mañana {hora}"
    fecha = f"{DIAS[momento.weekday()]} {momento.day} de {MESES[momento.month - 1]}"
    return f"el {fecha} {hora}"


def _anadir(texto: str, momento: datetime) -> dict:
    with _candado:
        nuevo_id = max((r["id"] for r in _recordatorios), default=0) + 1
        recordatorio = {
            "id": nuevo_id,
            "texto": texto,
            "cuando": momento.isoformat(timespec="seconds"),
        }
        _recordatorios.append(recordatorio)
        _guardar()
    return recordatorio


# ---------------------------------------------------------------- avisos en segundo plano


def iniciar_avisos(avisar: Callable[[str], None]) -> None:
    """Arranca el hilo que avisa cuando toca. La llama main.py al empezar.

    'avisar' recibe el texto del aviso y se encarga de mostrarlo.
    """
    _cargar()

    def vigilar() -> None:
        while True:
            ahora = _ahora()
            with _candado:
                pendientes = [r for r in _recordatorios if _cuando(r) <= ahora]
                if pendientes:
                    _recordatorios[:] = [
                        r for r in _recordatorios if r not in pendientes
                    ]
                    _guardar()
            for r in pendientes:
                retraso = ahora - _cuando(r)
                # Si se pasó con Echo cerrado, lo decimos.
                aviso = r["texto"]
                if retraso > timedelta(minutes=1):
                    aviso += f" (era para {_describir_momento(_cuando(r))})"
                avisar(aviso)
            threading.Event().wait(1)  # esperar 1 segundo

    # daemon=True: el hilo se cierra solo cuando se cierra Echo.
    threading.Thread(target=vigilar, daemon=True, name="avisos").start()


# ---------------------------------------------------------------- herramientas


def _numero(valor) -> int:
    """El modelo a veces manda los números como texto ("15"): los convertimos."""
    try:
        return max(0, int(float(valor or 0)))
    except (TypeError, ValueError):
        return 0


def _sin_tildes(texto: str) -> str:
    return texto.translate(str.maketrans("áéíóú", "aeiou"))


def _calcular_dia(dia: str, hora_del_dia: time) -> date | None:
    """Convierte 'hoy', 'mañana', 'pasado mañana', 'lunes'... o '2026-10-15' en
    una fecha. Lo calcula el código, no el modelo: los modelos pequeños se
    equivocan a menudo contando días."""
    dia = _sin_tildes((dia or "hoy").strip().lower()).removeprefix("el ")
    hoy = _ahora().date()
    if dia in ("", "hoy"):
        return hoy
    if dia == "mañana":
        return hoy + timedelta(days=1)
    if dia == "pasado mañana":
        return hoy + timedelta(days=2)
    dias_semana = [_sin_tildes(d) for d in DIAS]
    if dia in dias_semana:
        # El próximo día con ese nombre. Si es hoy y la hora ya ha pasado,
        # el de la semana que viene.
        faltan = (dias_semana.index(dia) - hoy.weekday()) % 7
        if faltan == 0 and hora_del_dia <= _ahora().time():
            faltan = 7
        return hoy + timedelta(days=faltan)
    try:
        if "-" in dia:  # 2026-10-15
            return date.fromisoformat(dia)
        partes = [int(p) for p in dia.split("/")]  # 15/10 o 15/10/2026
        if len(partes) == 3:
            return date(partes[2], partes[1], partes[0])
        if len(partes) == 2:  # sin año: este año, o el que viene si ya pasó
            fecha = date(hoy.year, partes[1], partes[0])
            return fecha if fecha >= hoy else fecha.replace(year=hoy.year + 1)
    except ValueError:
        pass
    return None


@herramienta
def poner_temporizador(
    horas: int = 0, minutos: int = 0, segundos: int = 0, nombre: str = ""
) -> str:
    """Pone un temporizador que avisa cuando pasa el tiempo. Úsala para "pon un temporizador de 10 minutos", "avísame en 30 segundos", "temporizador de hora y media"...

    Args:
        horas: Horas de duración (0 si no hay).
        minutos: Minutos de duración (0 si no hay).
        segundos: Segundos de duración (0 si no hay).
        nombre: Para qué es, por ejemplo "pasta". Vacío ("") si no lo dicen.
    """
    duracion = timedelta(
        hours=_numero(horas), minutes=_numero(minutos), seconds=_numero(segundos)
    )
    if not timedelta(0) < duracion <= timedelta(hours=24):
        return "El temporizador tiene que durar entre 1 segundo y 24 horas."
    momento = _ahora() + duracion
    texto = f"Temporizador de {nombre}" if nombre and nombre.strip() else "Temporizador"
    _anadir(texto, momento)
    return f"Temporizador de {duracion} puesto: avisaré a las {momento:%H:%M:%S}."


@herramienta
def crear_recordatorio(
    texto: str, dia: str = "", hora: str = "", en_minutos: int = 0
) -> str:
    """Crea un recordatorio que avisará en un momento concreto. Úsala para "recuérdame mañana a las 10 llamar al médico", "recuérdame el lunes...", "recuérdame en 20 minutos sacar la ropa"...

    Args:
        texto: Qué hay que recordar, por ejemplo "Llamar al médico".
        dia: Tal cual lo dicen: "hoy", "mañana", "pasado mañana", un día de la semana ("lunes") o una fecha ("2026-10-15" o "15/10"). Vacío ("") si dicen "dentro de X minutos".
        hora: Hora en formato 24 h "HH:MM", por ejemplo "09:30" o "18:00". Vacío ("") si dicen "dentro de X minutos".
        en_minutos: Si dicen "dentro de X minutos u horas", los minutos (2 horas = 120). 0 si dan día y hora.
    """
    texto = (texto or "").strip()
    if not texto:
        return "Falta qué hay que recordar."

    minutos = _numero(en_minutos)
    if minutos > 0:
        momento = _ahora() + timedelta(minutes=minutos)
    else:
        try:
            horas, minutos_hora = (hora or "").strip().split(":")
            hora_del_dia = time(int(horas), int(minutos_hora))
        except ValueError:
            return "Falta la hora (formato HH:MM). Pregunta al usuario a qué hora."
        fecha = _calcular_dia(dia, hora_del_dia)
        if fecha is None:
            return f"No entiendo el día '{dia}'. Pregunta al usuario qué día."
        # Hora local del ordenador, con su zona horaria.
        momento = datetime.combine(fecha, hora_del_dia).astimezone()
        if momento <= _ahora():
            return "Esa hora ya ha pasado. Pregunta al usuario para cuándo lo quiere."

    _anadir(texto, momento)
    return f"Recordatorio guardado para {_describir_momento(momento)}: {texto}."


@herramienta
def ver_recordatorios() -> str:
    """Lista los recordatorios y temporizadores pendientes, con su número. Úsala cuando pregunten qué recordatorios tienen o antes de borrar uno."""
    with _candado:
        pendientes = sorted(_recordatorios, key=_cuando)
    if not pendientes:
        return "No hay recordatorios pendientes."
    lineas = [
        f"Número {r['id']}: {r['texto']}, {_describir_momento(_cuando(r))}."
        for r in pendientes
    ]
    return "\n".join(lineas)


def _pregunta_borrar(numero: int) -> str:
    with _candado:
        r = next((r for r in _recordatorios if str(r["id"]) == str(numero)), None)
    if r is None:
        return f"¿Borro el recordatorio número {numero}?"
    return f"¿Borro el recordatorio '{r['texto']}' ({_describir_momento(_cuando(r))})?"


@herramienta
@requiere_confirmacion(_pregunta_borrar)
def borrar_recordatorio(numero: int) -> str:
    """Borra o cancela un recordatorio o temporizador pendiente. Antes usa ver_recordatorios para saber su número. Pide confirmación al usuario automáticamente.

    Args:
        numero: Número del recordatorio, tal y como sale en ver_recordatorios.
    """
    with _candado:
        r = next((r for r in _recordatorios if str(r["id"]) == str(numero)), None)
        if r is None:
            return f"No hay ningún recordatorio con el número {numero}."
        _recordatorios.remove(r)
        _guardar()
    return f"Borrado: {r['texto']}."
