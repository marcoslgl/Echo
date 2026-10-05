"""Adjuntar archivos al mensaje con @: "resume @Escritorio/apuntes.txt".

- Al escribir @, Tab completa la ruta (solo carpetas y archivos permitidos).
- Nombres con espacios van entre comillas: @"Escritorio/factura luz.docx".
- Al enviar, Echo lee cada archivo y se lo pasa al modelo pegado al mensaje.
- Un @ pegado a otra palabra (juan@gmail.com) no es un adjunto.

Usa las mismas reglas de seguridad que las herramientas de archivos.
"""

import re

from prompt_toolkit.completion import Completer, Completion

from echo.fechas import sin_tildes
from echo.tools import archivos

# Como mucho este texto de adjuntos por mensaje (unos 1700 tokens): más no
# cabe en la memoria de trabajo del modelo junto a todo lo demás.
MAX_CARACTERES = 6000


class ErrorAdjunto(Exception):
    """Un @adjunto que no se puede usar (no existe, no está permitido...)."""


# @"ruta con espacios" o @ruta_sin_espacios, al principio o tras un espacio.
# Los signos del final no son parte de la ruta: en "¿qué pone en @notas.md?"
# el archivo es "notas.md" (el +? coge lo mínimo y lo de detrás mira si sigue
# solo puntuación y luego un espacio o el final).
PATRON = re.compile(r'(?:(?<=\s)|^)@(?:"([^"]+)"|([^\s"]+?)(?=[?!,;:.)]*(?:\s|$)))')


def expandir(texto: str) -> tuple[str, list[str]]:
    """Lee los adjuntos del mensaje y los pega al final.

    Devuelve (mensaje para el modelo, descripciones de los adjuntos).
    Lanza ErrorAdjunto con la explicación si algún archivo no se puede leer.
    """
    referencias = [m.group(1) or m.group(2) for m in PATRON.finditer(texto)]
    if not referencias:
        return texto, []

    rutas = []
    for referencia in referencias:
        ruta = archivos.resolver(referencia)
        if isinstance(ruta, str):  # un texto: el motivo por el que no se puede
            raise ErrorAdjunto(f"@{referencia}: {ruta}")
        rutas.append(ruta)

    por_archivo = MAX_CARACTERES // len(rutas)  # el espacio se reparte
    bloques, descripciones = [], []
    for ruta in rutas:
        nombre = archivos.mostrar(ruta)
        try:
            contenido = archivos.leer_texto(ruta)
        except ValueError as error:
            raise ErrorAdjunto(f"@{nombre}: {error}.") from None
        except Exception as error:  # noqa: BLE001 (PDF roto...: lo contamos sin cerrar Echo)
            raise ErrorAdjunto(
                f"@{nombre}: está dañado o protegido ({error})."
            ) from None
        if not contenido.strip():
            raise ErrorAdjunto(f"@{nombre}: no tiene texto que pueda leer.")

        aviso = ""
        if len(contenido) > por_archivo:
            parte = por_archivo // archivos.CARACTERES_POR_PARTE + 1
            aviso = (
                f"\n[Adjunto cortado: solo el principio ({por_archivo} de {len(contenido)} "
                f"caracteres). Si hace falta más, usa leer_archivo desde la parte {parte}.]"
            )
            contenido = contenido[:por_archivo]
        bloques.append(
            f"--- Archivo adjunto: {nombre} ---\n{contenido}{aviso}\n--- Fin de {nombre} ---"
        )
        descripciones.append(
            f"{nombre} · {archivos.tamano(ruta.stat().st_size)}"
            + (" · solo el principio" if aviso else "")
        )

    # En el mensaje, cada @referencia pasa a ser el nombre del archivo.
    mensaje = PATRON.sub(lambda m: archivos.mostrar(rutas.pop(0)), texto)
    return mensaje + "\n\n" + "\n\n".join(bloques), descripciones


def _normalizar(texto: str) -> str:
    return sin_tildes(texto.lower())


class CompletadorArchivos(Completer):
    """Tab tras @: carpetas permitidas y lo que hay dentro."""

    def get_completions(self, documento, _evento):
        texto = documento.text_before_cursor
        # El último @ que empieza una palabra, con o sin comillas.
        encontrado = re.search(r'(?:(?<=\s)|^)@("?)([^"@]*)$', texto)
        if not encontrado:
            return
        comillas, escrito = encontrado.groups()
        if not comillas and " " in escrito:
            return  # sin comillas, un espacio termina la ruta
        reemplazar = len(comillas) + len(escrito)  # lo que hay tras la @
        carpeta, _, prefijo = escrito.rpartition("/")

        if not carpeta:  # todavía no hay carpeta: las permitidas
            for etiqueta in archivos.PERMITIDAS:
                if _normalizar(etiqueta).startswith(_normalizar(prefijo)):
                    yield Completion(
                        f"{etiqueta}/",
                        start_position=-reemplazar,
                        display_meta="carpeta",
                    )
            return

        base = archivos.resolver(carpeta, carpeta_valida=True)
        if isinstance(base, str):
            return  # no existe o no está permitida
        try:
            elementos = sorted(
                base.iterdir(), key=lambda e: (e.is_file(), e.name.lower())
            )
        except OSError:
            return
        for elemento in elementos[:300]:
            if elemento.name.startswith(".") or not archivos.permitido(elemento):
                continue
            if not _normalizar(elemento.name).startswith(_normalizar(prefijo)):
                continue
            es_carpeta = elemento.is_dir()
            ruta = f"{carpeta}/{elemento.name}" + ("/" if es_carpeta else "")
            if " " in ruta or comillas:
                # Con espacios, entre comillas. Si es carpeta, se dejan abiertas
                # para seguir completando dentro.
                insertar = f'"{ruta}' + ("" if es_carpeta else '"')
            else:
                insertar = ruta
            yield Completion(
                insertar,
                start_position=-reemplazar,
                display=elemento.name + ("/" if es_carpeta else ""),
                display_meta="carpeta"
                if es_carpeta
                else archivos.tamano(elemento.stat().st_size),
            )
