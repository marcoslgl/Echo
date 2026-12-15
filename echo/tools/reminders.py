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
    CANCELADA,
    coincide,
    es_si,
    herramienta,
    peticion_del_usuario,
    pide_varios,
    preguntar_al_usuario,
)

ARCHIVO = DATA / "reminders.json"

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


def pendientes() -> list[tuple[datetime, str]]:
    """Los recordatorios pendientes como (cuándo, texto), del más cercano al
    más lejano. La usa el comando /reminders."""
    with _candado:
        return sorted((_cuando(r), r["texto"]) for r in _recordatorios)


def resumen_pendientes() -> str:
    """Resumen corto para la barra de la consola: '2 recordatorios · próximo: ...'."""
    with _candado:
        pendientes = sorted(_recordatorios, key=_cuando)
    if not pendientes:
        return t("bar.no_reminders")
    proximo = pendientes[0]
    cuantos = (
        t("bar.one_reminder")
        if len(pendientes) == 1
        else t("bar.reminders", count=len(pendientes))
    )
    cuando = describe_moment(_cuando(proximo))
    return t("bar.next_reminder", count=cuantos, text=proximo["texto"], when=cuando)


# ---------------------------------------------------------------- avisos en segundo plano


def iniciar_avisos(avisar: Callable[[str], None]) -> None:
    """Arranca el hilo que avisa cuando toca. La llama main.py al empezar.

    'avisar' recibe el texto del aviso y se encarga de mostrarlo.
    """
    _cargar()

    def vigilar() -> None:
        while True:
            momento_actual = now()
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
                    aviso += f" (era para {describe_moment(_cuando(r))})"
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
        hours=to_int(horas), minutes=to_int(minutos), seconds=to_int(segundos)
    )
    if not timedelta(0) < duracion <= timedelta(hours=24):
        return "El temporizador tiene que durar entre 1 segundo y 24 horas."
    momento = now() + duracion
    nombre = (nombre or "").strip()
    if not nombre:
        texto = "Temporizador"
    elif strip_accents(nombre.lower()).startswith("temporizador"):
        # El modelo a veces ya pone "Temporizador de 10 minutos" como nombre:
        # sin esto quedaría "Temporizador de Temporizador de 10 minutos".
        texto = nombre[0].upper() + nombre[1:]
    else:
        texto = f"Temporizador de {nombre}"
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

    minutos = to_int(en_minutos)
    if minutos > 0:
        momento = now() + timedelta(minutes=minutos)
    else:
        hora_del_dia = parse_time(hora)
        if hora_del_dia is None:
            return "Falta la hora (formato HH:MM). Pregunta al usuario a qué hora."
        fecha = parse_day(complete_day(dia, peticion_del_usuario()), hora_del_dia)
        if fecha is None:
            return (
                f"No entiendo el día '{dia}'. Si el usuario ya ha dicho la fecha, vuelve a "
                "llamar a la herramienta con el día en formato DD/MM (p. ej. '16/10'). "
                "Pregúntale solo si de verdad no ha dicho qué día."
            )
        # Hora local del ordenador, con su zona horaria.
        momento = datetime.combine(fecha, hora_del_dia).astimezone()
        if momento <= now():
            return "Esa hora ya ha pasado. Pregunta al usuario para cuándo lo quiere."

    programar_aviso(texto, momento)
    return f"Recordatorio guardado para {describe_moment(momento)}: {texto}."


@herramienta
def ver_recordatorios() -> str:
    """Lista los recordatorios y temporizadores pendientes. Úsala cuando pregunten qué recordatorios tienen."""
    with _candado:
        pendientes = sorted(_recordatorios, key=_cuando)
    if not pendientes:
        return "No hay recordatorios pendientes."
    return "\n".join(
        f"{r['texto']}, {describe_moment(_cuando(r))}." for r in pendientes
    )


@herramienta
def borrar_recordatorio(texto: str, todos: bool = False) -> str:
    """Borra o cancela uno o varios recordatorios o temporizadores pendientes, buscándolos por lo que dicen. Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        texto: Palabras del recordatorio, por ejemplo "médico" o "temporizador".
        todos: true si quiere borrar TODOS los que coinciden ("borra los dos", "quita todos los temporizadores"); si no, false.
    """
    buscado = strip_accents((texto or "").strip().lower())
    if not buscado:
        return "Falta qué recordatorio borrar."
    with _candado:
        coincidencias = [r for r in _recordatorios if coincide(buscado, r["texto"])]
    if not coincidencias:
        return f"No hay ningún recordatorio con '{texto}'."

    def describir(r) -> str:
        return f"{r['texto']} ({describe_moment(_cuando(r))})"

    if len(coincidencias) > 1 and (es_si(todos) or pide_varios()):  # todos a la vez
        lista = "; ".join(describir(r) for r in coincidencias)
        if not preguntar_al_usuario(
            f"¿Borro estos {len(coincidencias)} recordatorios: {lista}?"
        ):
            return CANCELADA
        with _candado:
            for r in coincidencias:
                if r in _recordatorios:  # por si alguno saltó mientras preguntaba
                    _recordatorios.remove(r)
            _guardar()
        return f"Borrados {len(coincidencias)} recordatorios: {lista}."

    if len(coincidencias) > 1:
        # Copias idénticas: se borra una y se quedan las demás.
        if len({describir(r) for r in coincidencias}) == 1:
            r = coincidencias[-1]
            if not preguntar_al_usuario(
                f"Hay {len(coincidencias)} copias iguales de '{describir(r)}'. "
                "¿Borro una y dejo las demás?"
            ):
                return CANCELADA
            with _candado:
                if r in _recordatorios:
                    _recordatorios.remove(r)
                    _guardar()
            return f"Borrada una copia repetida de: {describir(r)}."
        opciones = "; ".join(describir(r) for r in coincidencias)
        return (
            f"Hay varios recordatorios con '{texto}': {opciones}. Pregunta al usuario "
            "cuál, o vuelve a llamarla con todos=true si quiere borrarlos todos."
        )

    r = coincidencias[0]
    if not preguntar_al_usuario(
        f"¿Borro el recordatorio '{r['texto']}' ({describe_moment(_cuando(r))})?"
    ):
        return CANCELADA
    with _candado:
        if r in _recordatorios:  # por si el aviso saltó mientras preguntaba
            _recordatorios.remove(r)
            _guardar()
    return f"Borrado: {r['texto']}."
