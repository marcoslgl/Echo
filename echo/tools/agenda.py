"""Agenda: eventos con fecha (exámenes, citas médicas...) para consultarlos.

Diferencia con los recordatorios: un recordatorio AVISA a una hora y desaparece;
la agenda GUARDA eventos para preguntar por ellos ("¿qué tengo esta semana?").

- Se guarda en data/agenda.json (no se sube a git).
- El modelo nunca ve la agenda entera: solo lo que consulta con las herramientas.
- Al añadir un evento con hora, Echo pregunta si quiero un aviso antes.
- Si está conectada con Google Calendar (echo/google_calendar.py), agenda.json
  es una copia local: lo que apunto o borro va también a Google, y lo de Google
  se descarga al abrir Echo, cada 5 minutos y antes de cada consulta.
"""

import json
import threading
import time
from contextlib import suppress
from datetime import date, datetime, timedelta

from echo import google_calendar as google
from echo.config import RAIZ, cargar_config
from echo.fechas import (
    ahora,
    calcular_dia,
    completar_dia,
    describir_momento,
    hoy,
    leer_hora,
    nombre_dia,
    separar_fecha,
    sin_tildes,
)
from echo.tools import (
    CANCELADA,
    coincide,
    es_si,
    herramienta,
    peticion_del_usuario,
    pide_varios,
    preguntar_al_usuario,
)
from echo.tools.reminders import programar_aviso

ARCHIVO = RAIZ / "data" / "agenda.json"

# Cuánto antes avisar de un evento con hora (si digo que sí). Se cambia en la config.
MINUTOS_AVISO = cargar_config().get("agenda", {}).get("aviso_minutos_antes", 60)


# ---------------------------------------------------------------- guardar y cargar
# Cada evento: {"id": 1, "titulo": "Examen de física", "fecha": "2026-10-15", "hora": "09:00"}
# "hora" es "" si es de día completo. Con Google Calendar, además "google_id":
# el identificador del evento en Google (sin él, aún no se ha subido).

# Solo uno a la vez cambia la agenda: la sincronización va en otro hilo, y sin
# esto podría pisar un evento recién apuntado.
_candado = threading.RLock()


def _cargar() -> list[dict]:
    if ARCHIVO.exists():
        return json.loads(ARCHIVO.read_text(encoding="utf-8"))
    return []


def _guardar(eventos: list[dict]) -> None:
    # Primero a un archivo temporal y luego se cambia por el bueno: quien lea
    # a la vez (la barra de la consola) nunca ve el archivo a medio escribir.
    ARCHIVO.parent.mkdir(exist_ok=True)
    temporal = ARCHIVO.with_suffix(".tmp")
    temporal.write_text(
        json.dumps(eventos, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    temporal.replace(ARCHIVO)


# ---------------------------------------------------------------- Google Calendar

DIAS_ATRAS = 60  # lo que se sincroniza: de hace 2 meses...
DIAS_ADELANTE = 365  # ...a dentro de un año
CADA_MINUTOS = 5  # cada cuánto se pone al día en segundo plano
_ultima_sincronizacion = 0.0  # time.monotonic() de la última que salió bien


def sincronizar(si_hace_mas_de: float = 0) -> None:
    """Pone la copia local al día con Google Calendar, en los dos sentidos.

    1. Sube lo apuntado sin conexión (eventos sin google_id que no han pasado).
    2. Descarga lo de Google y sustituye lo que había en esas fechas: así entra
       lo añadido desde el móvil y sale lo borrado allí.
    Sin conexión no hace nada: la agenda sigue con la última copia.
    'si_hace_mas_de': segundos; si la última fue más reciente, no repite.
    """
    global _ultima_sincronizacion
    if not google.activo():
        return
    if time.monotonic() - _ultima_sincronizacion < si_hace_mas_de:
        return
    # Si otro está cambiando la agenda (o esperando un "sí"), ya se hará luego.
    if not _candado.acquire(blocking=False):
        return
    try:
        eventos = _cargar()
        for evento in eventos:
            if not evento.get("google_id") and _fecha(evento) >= hoy():
                evento["google_id"] = google.crear(
                    evento["titulo"], evento["fecha"], evento["hora"]
                )
                _guardar(eventos)  # uno a uno: si se corta, no se sube dos veces

        desde = hoy() - timedelta(days=DIAS_ATRAS)
        hasta = hoy() + timedelta(days=DIAS_ADELANTE)
        de_google = google.descargar(desde, hasta)
        # Se quedan los de fuera de esas fechas y los antiguos que nunca se subieron.
        quedan = [
            e
            for e in eventos
            if not desde <= _fecha(e) <= hasta or not e.get("google_id")
        ]
        siguiente = max((e["id"] for e in quedan), default=0)
        for numero, evento in enumerate(de_google, siguiente + 1):
            evento["id"] = numero
        _guardar(quedan + de_google)
        _ultima_sincronizacion = time.monotonic()
    except google.SinConexion:
        pass  # sin internet: se reintenta más tarde
    finally:
        _candado.release()


def iniciar_sincronizacion() -> None:
    """Hilo en segundo plano: sincroniza al abrir Echo y cada CADA_MINUTOS."""
    if not google.activo():
        return

    def bucle() -> None:
        while True:
            # Un fallo raro no debe parar el hilo: se reintenta en la siguiente vuelta.
            with suppress(Exception):
                sincronizar()
            time.sleep(CADA_MINUTOS * 60)

    # daemon: al cerrar Echo, el hilo se cierra con él.
    threading.Thread(target=bucle, daemon=True).start()


def _borrar_de_google(eventos: list[dict]) -> str | None:
    """Borra de Google los que estén allí. Devuelve el problema, o None si va bien."""
    for evento in eventos:
        if evento.get("google_id") and google.activo():
            try:
                google.borrar(evento["google_id"])
            except google.SinConexion as error:
                # Lo que sí se haya borrado allí desaparece en la próxima sincronización.
                return (
                    f"No he podido borrarlo de Google Calendar ({error}). Sigue en la "
                    "agenda: díselo al usuario para que lo intente cuando haya conexión."
                )
    return None


def _fecha(evento: dict) -> date:
    return date.fromisoformat(evento["fecha"])


def _orden(evento: dict) -> tuple:
    """Para ordenar: por fecha y, dentro del día, primero los de día completo."""
    return (evento["fecha"], evento["hora"] or "00:00")


def _describir(evento: dict) -> str:
    """'Examen de física, el jueves 15 de octubre a las 09:00'."""
    cuando = nombre_dia(_fecha(evento))
    if evento["hora"]:
        cuando += f" a las {evento['hora']}"
    return f"{evento['titulo']}, {cuando}"


DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def resumen_proximo_evento() -> str:
    """Resumen corto para la barra de la consola: 'Trabajo de IA, lunes 16:00'."""
    momento = ahora()
    hora_actual = f"{momento:%H:%M}"
    # Los que aún no han pasado (los de hoy con hora, solo si esa hora no ha llegado).
    futuros = [
        e
        for e in _cargar()
        if _fecha(e) > momento.date()
        or (_fecha(e) == momento.date() and (not e["hora"] or e["hora"] >= hora_actual))
    ]
    if not futuros:
        return "agenda libre"
    evento = min(futuros, key=_orden)
    dias = (_fecha(evento) - momento.date()).days
    if dias == 0:
        cuando = "hoy"
    elif dias == 1:
        cuando = "mañana"
    elif dias < 7:
        cuando = DIAS_SEMANA[_fecha(evento).weekday()]
    else:
        cuando = f"{_fecha(evento):%d/%m}"
    if evento["hora"]:
        cuando += f" {evento['hora']}"
    return f"{evento['titulo']}, {cuando}"


def _listar(eventos: list[dict], vacio: str) -> str:
    if not eventos:
        return vacio
    return "\n".join(_describir(e) + "." for e in sorted(eventos, key=_orden))


# ---------------------------------------------------------------- periodos

# Periodos que entiende la agenda (para autocompletar /calendar con Tab).
PERIODOS = [
    "hoy",
    "mañana",
    "esta semana",
    "próxima semana",
    "fin de semana",
    "este mes",
    "próximo mes",
]


# Cuántos días se miran si pregunto por la agenda sin decir un periodo.
DIAS_POR_DEFECTO = 7
# Formas de decir "sin periodo concreto" (ya sin tildes ni mayúsculas).
SIN_PERIODO = ("", "proximos dias", "lo proximo", "proximamente", "en general")


def _calcular_periodo(periodo: str) -> tuple[date, date] | None:
    """'esta semana' -> (hoy, domingo). Devuelve (desde, hasta), ambos incluidos."""
    texto = sin_tildes((periodo or "").strip().lower()).replace("_", " ")
    dia_de_hoy = hoy()
    lunes = dia_de_hoy - timedelta(days=dia_de_hoy.weekday())
    primero_de_mes = dia_de_hoy.replace(day=1)
    primero_del_siguiente = (primero_de_mes + timedelta(days=32)).replace(day=1)

    if texto in SIN_PERIODO:
        # Sin periodo concreto: lo que viene en los próximos 7 días.
        return dia_de_hoy, dia_de_hoy + timedelta(days=DIAS_POR_DEFECTO - 1)
    if texto in ("esta semana", "semana"):
        return dia_de_hoy, lunes + timedelta(days=6)
    if texto in ("proxima semana", "semana que viene"):
        return lunes + timedelta(days=7), lunes + timedelta(days=13)
    if texto in ("fin de semana", "este fin de semana"):
        sabado = lunes + timedelta(days=5)
        return max(sabado, dia_de_hoy), lunes + timedelta(days=6)
    if texto in ("este mes", "mes"):
        return dia_de_hoy, primero_del_siguiente - timedelta(days=1)
    if texto in ("proximo mes", "mes que viene"):
        despues = (primero_del_siguiente + timedelta(days=32)).replace(day=1)
        return primero_del_siguiente, despues - timedelta(days=1)
    # Un día suelto: "hoy", "mañana", "lunes", "15/10"...
    dia = calcular_dia(periodo)
    return (dia, dia) if dia else None


def eventos_del_periodo(periodo: str = "") -> tuple[list[dict], date, date] | None:
    """Eventos de un periodo, ordenados, con las fechas que abarca.

    Devuelve None si no entiende el periodo. La usa el comando /calendar.
    """
    rango = _calcular_periodo(periodo)
    if rango is None:
        return None
    desde, hasta = rango
    eventos = [e for e in _cargar() if desde <= _fecha(e) <= hasta]
    return sorted(eventos, key=_orden), desde, hasta


def describir_evento(evento: dict) -> str:
    """'Examen de física, el jueves 15 de octubre a las 09:00'."""
    return _describir(evento)


def siguiente_evento_despues(fecha: date) -> dict | None:
    """El primer evento después de una fecha (para decir "lo siguiente")."""
    despues = sorted((e for e in _cargar() if _fecha(e) > fecha), key=_orden)
    return despues[0] if despues else None


# ---------------------------------------------------------------- herramientas


@herramienta
def anadir_evento(titulo: str, dia: str = "", hora: str = "") -> str:
    """Apunta un evento en la agenda (examen, cita médica, cumpleaños...). Úsala cuando digan "apunta", "tengo un examen el...", "añade a la agenda"...

    Args:
        titulo: Qué es, por ejemplo "Examen de física" o "Cita con el dentista".
        dia: Tal cual lo dicen: "mañana", "pasado mañana", un día de la semana ("lunes") o una fecha ("2026-10-15" o "15/10").
        hora: Hora en formato 24 h "HH:MM", por ejemplo "09:00", SOLO si la dicen. Si no dicen hora, vacío (""): nunca te la inventes.
    """
    titulo = (titulo or "").strip()
    if not titulo:
        return "Falta qué evento es."
    if not (dia or "").strip():
        return "Falta el día. Pregunta al usuario qué día es."

    # El modelo a veces pone "00:00" cuando no le he dicho hora: nadie tiene
    # un examen a medianoche, así que lo tratamos como "sin hora".
    if (hora or "").strip() in ("00:00", "0:00"):
        hora = ""
    hora_del_dia = None
    if (hora or "").strip():
        hora_del_dia = leer_hora(hora)
        if hora_del_dia is None:
            return "Hora no válida (formato HH:MM). Pregunta al usuario a qué hora es."
    fecha = calcular_dia(completar_dia(dia, peticion_del_usuario()), hora_del_dia)
    if fecha is None:
        return (
            f"No entiendo el día '{dia}'. Si el usuario ya ha dicho la fecha, vuelve a "
            "llamar a la herramienta con el día en formato DD/MM (p. ej. '16/10'). "
            "Pregúntale solo si de verdad no ha dicho qué día."
        )

    with _candado:
        eventos = _cargar()
        evento = {
            "id": max((e["id"] for e in eventos), default=0) + 1,
            "titulo": titulo,
            "fecha": fecha.isoformat(),
            "hora": f"{hora_del_dia:%H:%M}" if hora_del_dia else "",
        }
        en_google = ""
        if google.activo():
            try:
                evento["google_id"] = google.crear(
                    titulo, evento["fecha"], evento["hora"]
                )
                en_google = " y en Google Calendar"
            except google.SinConexion:
                # Se queda sin google_id: la sincronización lo subirá luego.
                en_google = (
                    " (sin conexión con Google Calendar: lo subiré en cuanto pueda)"
                )
        eventos.append(evento)
        _guardar(eventos)
    resultado = f"Apuntado en la agenda{en_google}: {_describir(evento)}."

    # Si tiene hora y aún da tiempo, ofrecer un aviso antes (lo pregunta el código).
    if hora_del_dia:
        momento = datetime.combine(fecha, hora_del_dia).astimezone()
        aviso = momento - timedelta(minutes=MINUTOS_AVISO)
        if aviso > datetime.now().astimezone() and preguntar_al_usuario(
            f"¿Quieres que te avise {MINUTOS_AVISO} minutos antes?"
        ):
            programar_aviso(f"{titulo} a las {hora_del_dia:%H:%M}", aviso)
            resultado += f" También he puesto un aviso {describir_momento(aviso)}."
    return resultado


@herramienta
def ver_agenda(periodo: str = "") -> str:
    """Dice qué eventos hay en la agenda en un periodo. Úsala para "¿qué tengo en la agenda?", "¿qué tengo hoy?", "¿qué tengo esta semana?", "¿tengo algo el lunes?"...

    Args:
        periodo: "próximos días" si el usuario no dice ningún periodo (p. ej. "¿qué tengo en la agenda?", "¿qué tengo pendiente?"): mira los próximos 7 días. Si lo dice: "hoy", "mañana", "esta semana", "próxima semana", "fin de semana", "este mes", "próximo mes" o un día ("lunes", "15/10"). Usa "hoy" solo si dice "hoy".
    """
    rango = _calcular_periodo(completar_dia(periodo, peticion_del_usuario()))
    if rango is None:
        return f"No entiendo el periodo '{periodo}'."
    desde, hasta = rango
    sincronizar(si_hace_mas_de=60)  # por si he añadido algo desde el móvil
    todos = _cargar()
    eventos = [e for e in todos if desde <= _fecha(e) <= hasta]
    if eventos:
        return _listar(eventos, "")
    # Nada en ese periodo: decimos cuál es lo siguiente, para no dejarlo en "nada".
    despues = sorted((e for e in todos if _fecha(e) > hasta), key=_orden)
    if sin_tildes((periodo or "").strip().lower()) in SIN_PERIODO:
        vacio = f"No hay nada en la agenda en los próximos {DIAS_POR_DEFECTO} días."
    else:
        vacio = "No hay nada en la agenda en ese periodo."
    if despues:
        vacio += f" Lo siguiente: {_describir(despues[0])}."
    # "¿Qué horario tengo el jueves?" suele ser el horario de clase, que está
    # en sus documentos, no en la agenda.
    return vacio + (
        " Si preguntaba por su horario de clases, búscalo también con "
        "buscar_en_documentos."
    )


@herramienta
def buscar_en_agenda(texto: str) -> str:
    """Busca eventos de la agenda por su nombre. Úsala para "¿cuándo es el examen de física?", "¿cuándo tenía el dentista?"...

    Args:
        texto: Palabra o palabras a buscar, por ejemplo "física" o "dentista".
    """
    buscado = sin_tildes((texto or "").strip().lower())
    if not buscado:
        return "Falta qué buscar."
    sincronizar(si_hace_mas_de=60)
    eventos = [e for e in _cargar() if coincide(buscado, e["titulo"])]
    # Primero los que aún no han pasado.
    futuros = [e for e in eventos if _fecha(e) >= hoy()]
    pasados = [e for e in eventos if _fecha(e) < hoy()]
    if not eventos:
        # Fechas de exámenes, entregas... a menudo están en un horario o una
        # guía de clase, no en la agenda.
        return (
            f"No hay nada en la agenda con '{texto}'. Si puede estar en sus "
            "documentos (un horario, una guía de clase...), búscalo con "
            "buscar_en_documentos antes de responder."
        )
    texto_resultado = _listar(futuros, "")
    if pasados:
        texto_resultado += "\nYa pasados:\n" + _listar(pasados, "")
    return texto_resultado.strip()


@herramienta
def borrar_evento(texto: str, todos: bool = False) -> str:
    """Borra uno o varios eventos de la agenda, buscándolos por su nombre. Llámala directamente, sin preguntar tú antes: la propia herramienta pide confirmación al usuario.

    Args:
        texto: Palabras del evento tal y como las dice el usuario, por ejemplo "dentista", "examen de física" o "citas del 16".
        todos: true si quiere borrar TODOS los que coinciden ("borra las dos", "borra todos los exámenes"); si no, false.
    """
    # Con el candado de principio a fin: mientras espero el "sí" del usuario,
    # la sincronización no puede cambiar la lista que le he enseñado.
    with _candado:
        sincronizar(si_hace_mas_de=60)
        return _borrar_evento(texto, todos)


def _borrar_evento(texto: str, todos: bool) -> str:
    buscado = sin_tildes((texto or "").strip().lower())
    if not buscado:
        return "Falta qué evento borrar."
    eventos = _cargar()
    coincidencias = [e for e in eventos if coincide(buscado, e["titulo"])]
    if not coincidencias:
        # ¿Lo busca por el día? ("citas del 16", "todo lo del 16 de octubre").
        # Solo si el nombre no encaja: así "Examen tema 3" no se lee como el día 3.
        fecha, resto = separar_fecha(buscado)
        if fecha is not None:
            coincidencias = [
                e
                for e in eventos
                if _fecha(e) == fecha
                and coincide(resto, e["titulo"], si_no_hay_palabras=True)
            ]
    if not coincidencias:
        return f"No hay ningún evento con '{texto}' en la agenda."
    coincidencias.sort(key=_orden)

    if len(coincidencias) > 1 and (es_si(todos) or pide_varios()):  # todos a la vez
        lista = "; ".join(_describir(e) for e in coincidencias)
        if not preguntar_al_usuario(
            f"¿Borro estos {len(coincidencias)} eventos de la agenda: {lista}?"
        ):
            return CANCELADA
        if problema := _borrar_de_google(coincidencias):
            return problema
        _guardar([e for e in eventos if e not in coincidencias])
        return f"Borrados {len(coincidencias)} eventos de la agenda: {lista}."

    if len(coincidencias) > 1:
        # Copias idénticas (apuntado dos veces): no hay "cuál" que elegir, se
        # borra una y se quedan las demás.
        if len({_describir(e) for e in coincidencias}) == 1:
            evento = coincidencias[-1]
            if not preguntar_al_usuario(
                f"Hay {len(coincidencias)} copias iguales de '{_describir(evento)}'. "
                "¿Borro una y dejo las demás?"
            ):
                return CANCELADA
            if problema := _borrar_de_google([evento]):
                return problema
            eventos.remove(evento)
            _guardar(eventos)
            return f"Borrada una copia repetida de: {_describir(evento)}."
        opciones = "; ".join(_describir(e) for e in coincidencias)
        return (
            f"Hay varios eventos con '{texto}': {opciones}. Pregunta al usuario cuál "
            "quiere borrar, o vuelve a llamarla con todos=true si quiere borrarlos todos."
        )

    evento = coincidencias[0]
    if not preguntar_al_usuario(f"¿Borro de la agenda '{_describir(evento)}'?"):
        return CANCELADA
    if problema := _borrar_de_google([evento]):
        return problema
    eventos.remove(evento)
    _guardar(eventos)
    return f"Borrado de la agenda: {evento['titulo']}."
