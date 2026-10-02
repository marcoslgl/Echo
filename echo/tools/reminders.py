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
from datetime import datetime, timedelta

from echo.config import RAIZ
from echo.fechas import ahora, calcular_dia, describir_momento, leer_hora, numero
from echo.tools import herramienta, requiere_confirmacion

ARCHIVO = RAIZ / "data" / "recordatorios.json"

# Lista de recordatorios: {"id": 1, "texto": "...", "cuando": "2026-10-03T10:00:00"}
# El candado (Lock) evita que el hilo de avisos y el chat la toquen a la vez.
_candado = threading.Lock()
_recordatorios: list[dict] = []


# ---------------------------------------------------------------- guardar y cargar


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


def programar_aviso(texto: str, momento: datetime) -> dict:
    """Guarda un aviso para un momento concreto. La usan las herramientas de
    aquí y también otras (p. ej. la agenda, para avisar antes de un evento)."""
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
            momento_actual = ahora()
            with _candado:
                pendientes = [r for r in _recordatorios if _cuando(r) <= momento_actual]
                if pendientes:
                    _recordatorios[:] = [
                        r for r in _recordatorios if r not in pendientes
                    ]
                    _guardar()
            for r in pendientes:
                retraso = momento_actual - _cuando(r)
                # Si se pasó con Echo cerrado, lo decimos.
                aviso = r["texto"]
                if retraso > timedelta(minutes=1):
                    aviso += f" (era para {describir_momento(_cuando(r))})"
                avisar(aviso)
            threading.Event().wait(1)  # esperar 1 segundo

    # daemon=True: el hilo se cierra solo cuando se cierra Echo.
    threading.Thread(target=vigilar, daemon=True, name="avisos").start()


# ---------------------------------------------------------------- herramientas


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
        hours=numero(horas), minutes=numero(minutos), seconds=numero(segundos)
    )
    if not timedelta(0) < duracion <= timedelta(hours=24):
        return "El temporizador tiene que durar entre 1 segundo y 24 horas."
    momento = ahora() + duracion
    texto = f"Temporizador de {nombre}" if nombre and nombre.strip() else "Temporizador"
    programar_aviso(texto, momento)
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

    minutos = numero(en_minutos)
    if minutos > 0:
        momento = ahora() + timedelta(minutes=minutos)
    else:
        hora_del_dia = leer_hora(hora)
        if hora_del_dia is None:
            return "Falta la hora (formato HH:MM). Pregunta al usuario a qué hora."
        fecha = calcular_dia(dia, hora_del_dia)
        if fecha is None:
            return f"No entiendo el día '{dia}'. Pregunta al usuario qué día."
        # Hora local del ordenador, con su zona horaria.
        momento = datetime.combine(fecha, hora_del_dia).astimezone()
        if momento <= ahora():
            return "Esa hora ya ha pasado. Pregunta al usuario para cuándo lo quiere."

    programar_aviso(texto, momento)
    return f"Recordatorio guardado para {describir_momento(momento)}: {texto}."


@herramienta
def ver_recordatorios() -> str:
    """Lista los recordatorios y temporizadores pendientes, con su número. Úsala cuando pregunten qué recordatorios tienen o antes de borrar uno."""
    with _candado:
        pendientes = sorted(_recordatorios, key=_cuando)
    if not pendientes:
        return "No hay recordatorios pendientes."
    lineas = [
        f"Número {r['id']}: {r['texto']}, {describir_momento(_cuando(r))}."
        for r in pendientes
    ]
    return "\n".join(lineas)


def _pregunta_borrar(numero: int) -> str:
    with _candado:
        r = next((r for r in _recordatorios if str(r["id"]) == str(numero)), None)
    if r is None:
        return f"¿Borro el recordatorio número {numero}?"
    return f"¿Borro el recordatorio '{r['texto']}' ({describir_momento(_cuando(r))})?"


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
