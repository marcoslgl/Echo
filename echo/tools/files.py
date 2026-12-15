"""Archivos: buscar, leer y listar, SOLO lectura y SOLO en carpetas permitidas.

Seguridad:
- Echo solo mira dentro de las carpetas de archivos.carpetas (config.yaml).
  Por defecto: Documentos, Escritorio y Descargas.
- Nunca entra en su propia carpeta (ahí están .env y data/), ni en carpetas
  como .ssh o .git, ni lee archivos de secretos (.env, claves...).
- No puede escribir, mover ni borrar nada: no hay ninguna función para eso.

Los archivos largos se leen por partes, porque no caben enteros en la memoria
de trabajo del modelo.
"""

import ctypes
import logging
import math
import os
import re
import uuid
from datetime import datetime
from pathlib import Path

from echo.config import ROOT, load_config
from echo.dates import strip_accents
from echo.tools import herramienta

# pypdf escribe avisos ("EOF marker not found"...) que saldrían en medio de la
# consola. Solo queremos sus errores de verdad, y esos ya los capturamos.
logging.getLogger("pypdf").setLevel(logging.ERROR)

# Cuántos caracteres se leen de una vez (~900 tokens). El resto, por partes.
CARACTERES_POR_PARTE = 3000
MAX_RESULTADOS = 15
MAX_ARCHIVOS_REVISADOS = 50_000  # para que una búsqueda nunca tarde demasiado

# Carpetas especiales de Windows: se piden al sistema porque pueden estar en
# otro sitio (por ejemplo, dentro de OneDrive).
CARPETAS_DE_WINDOWS = {
    "escritorio": ("Escritorio", "{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}", "Desktop"),
    "documentos": ("Documentos", "{FDD39AD0-238F-46AF-ADB4-6C85480369C7}", "Documents"),
    "descargas": ("Descargas", "{374DE290-123F-4565-9164-39C4925E467B}", "Downloads"),
}
# English names (the ones in config.yaml); the Spanish ones are still valid.
CARPETAS_DE_WINDOWS |= {
    "desktop": CARPETAS_DE_WINDOWS["escritorio"],
    "documents": CARPETAS_DE_WINDOWS["documentos"],
    "downloads": CARPETAS_DE_WINDOWS["descargas"],
}

# Nunca se entra en estas carpetas ni se leen estos archivos.
CARPETAS_PROHIBIDAS = {
    ".git",
    ".ssh",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "appdata",
}
ARCHIVOS_PROHIBIDOS = {".env", "id_rsa", "id_ed25519", "id_ecdsa"}
EXTENSIONES_PROHIBIDAS = {".pem", ".key", ".pfx", ".p12", ".kdbx", ".env"}

# Lo que sabe leer como texto.
EXTENSIONES_TEXTO = {
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".log",
    ".ini",
    ".yaml",
    ".yml",
    ".xml",
    ".html",
    ".htm",
    ".css",
    ".js",
    ".ts",
    ".py",
    ".java",
    ".c",
    ".cpp",
    ".h",
    ".cs",
    ".sql",
    ".sh",
    ".bat",
    ".ps1",
    ".tex",
    ".srt",
    ".rtf",
}


# ---------------------------------------------------------------- carpetas permitidas


def _carpeta_de_windows(guid: str) -> Path | None:
    """Ruta real de una carpeta especial (SHGetKnownFolderPath de Windows)."""
    try:
        guid_bytes = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(guid).bytes_le)
        ruta = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(
            guid_bytes, 0, None, ctypes.byref(ruta)
        ):
            return None
        resultado = Path(ruta.value)
        ctypes.windll.ole32.CoTaskMemFree(ruta)
        return resultado
    except (AttributeError, OSError, ValueError):  # no es Windows
        return None


def _carpetas_permitidas() -> dict[str, Path]:
    """{"Escritorio": Path(...), ...} según archivos.carpetas de la configuración."""
    nombres = load_config().get("files", {}).get("folders") or []
    carpetas = {}
    for nombre in nombres:
        clave = strip_accents(str(nombre).strip().lower())
        if clave in CARPETAS_DE_WINDOWS:
            etiqueta, guid, en_ingles = CARPETAS_DE_WINDOWS[clave]
            ruta = _carpeta_de_windows(guid) or Path.home() / en_ingles
        else:  # una ruta escrita a mano (en config.local.yaml)
            ruta = Path(os.path.expanduser(str(nombre)))
            etiqueta = ruta.name
        if ruta.is_dir():
            carpetas[etiqueta] = ruta.resolve()
    return carpetas


PERMITIDAS = _carpetas_permitidas()


def _dentro_de(ruta: Path, carpeta: Path) -> bool:
    return ruta == carpeta or carpeta in ruta.parents


def permitido(ruta: Path) -> bool:
    """¿Puede Echo mirar esta ruta?"""
    ruta = ruta.resolve()  # resuelve "..", accesos directos de carpeta, etc.
    base = next((c for c in PERMITIDAS.values() if _dentro_de(ruta, c)), None)
    if base is None:
        return False  # fuera de las carpetas permitidas
    if _dentro_de(ruta, ROOT.resolve()):
        return False  # la carpeta de Echo: secretos y datos personales
    # Solo se mira lo que hay por debajo de la carpeta permitida (si no, una
    # carpeta permitida que viviera dentro de "AppData" quedaría bloqueada).
    if any(
        parte.lower() in CARPETAS_PROHIBIDAS for parte in ruta.relative_to(base).parts
    ):
        return False
    nombre = ruta.name.lower()
    return not (
        nombre in ARCHIVOS_PROHIBIDOS
        or ruta.suffix.lower() in EXTENSIONES_PROHIBIDAS
        or nombre.startswith(".env")
    )


def mostrar(ruta: Path) -> str:
    """'Escritorio/apuntes/tema1.pdf' (sin revelar C:/Users/...)."""
    ruta = ruta.resolve()
    for etiqueta, carpeta in PERMITIDAS.items():
        if _dentro_de(ruta, carpeta):
            relativa = ruta.relative_to(carpeta).as_posix()
            return etiqueta if relativa == "." else f"{etiqueta}/{relativa}"
    return ruta.name


def recorrer(carpeta: Path, carpetas: bool = False, excluir: frozenset = frozenset()):
    """Todos los archivos permitidos de una carpeta y sus subcarpetas (o, con
    carpetas=True, las subcarpetas). Para en MAX_ARCHIVOS_REVISADOS.

    excluir: nombres de carpetas (en minúsculas) en las que ni se entra.
    """
    revisados = 0
    for raiz, subcarpetas, archivos in os.walk(carpeta):
        # Quitar de la lista las carpetas que no hay que visitar (os.walk lo respeta).
        subcarpetas[:] = [
            s
            for s in subcarpetas
            if not s.startswith(".")
            and s.lower() not in excluir
            and permitido(Path(raiz) / s)
        ]
        for nombre in subcarpetas if carpetas else archivos:
            revisados += 1
            if revisados > MAX_ARCHIVOS_REVISADOS:
                return
            ruta = Path(raiz) / nombre
            if permitido(ruta):
                yield ruta


# Palabras que no cuentan al buscar: "la factura de la luz" busca "factura" y "luz".
PALABRAS_VACIAS = {
    "el",
    "la",
    "los",
    "las",
    "un",
    "una",
    "de",
    "del",
    "mi",
    "mis",
    "y",
    "en",
    "archivo",
    "fichero",
    "documento",
    "carpeta",
}


def _coincide(ruta: Path, buscado: str) -> int:
    """0 si no se parece; 2 si el nombre es exactamente lo buscado; 1 si
    contiene todas sus palabras ("factura de la luz" -> "factura luz.docx")."""
    nombre, solo_nombre = _palabras(ruta.name), _palabras(ruta.stem)
    buscado = _palabras(buscado)
    if buscado in (nombre, solo_nombre):
        return 2
    palabras = [p for p in buscado.split() if p not in PALABRAS_VACIAS]
    return 1 if palabras and all(p in nombre for p in palabras) else 0


def _palabras(texto: str) -> str:
    """Para comparar nombres: sin tildes ni mayúsculas, y _ - . como espacios
    ("Ensayo_IA.txt" y "ensayo ia txt" quedan iguales)."""
    return " ".join(re.split(r"[\s_\-.]+", strip_accents(texto.lower()))).strip()


def _buscar(buscado: str, carpetas: bool = False) -> list[Path]:
    """Archivos (o carpetas) que se parecen a lo buscado, los exactos primero."""
    encontrados = [
        (puntos, ruta)
        for carpeta in PERMITIDAS.values()
        for ruta in recorrer(carpeta, carpetas)
        if (puntos := _coincide(ruta, buscado))
    ]
    exactos = [r for p, r in encontrados if p == 2]
    return exactos or [r for _, r in encontrados]


# ---------------------------------------------------------------- encontrar un archivo


def resolver(texto: str, carpeta_valida: bool = False) -> Path | str:
    """De lo que escribe el usuario o el modelo a una ruta permitida.

    Acepta "Escritorio/apuntes.txt", "apuntes" o "los apuntes de física" (lo
    busca) o una ruta completa. Devuelve la ruta, o un texto con el problema.
    """
    texto = texto.strip().strip('"').lstrip("@").replace("\\", "/").strip("/")
    if not texto:
        return "Falta qué archivo."
    primera, _, resto = texto.partition("/")
    etiquetas = {strip_accents(e.lower()): c for e, c in PERMITIDAS.items()}
    que = "carpeta" if carpeta_valida else "archivo"

    if strip_accents(primera.lower()) in etiquetas:
        ruta = etiquetas[strip_accents(primera.lower())] / resto
    elif Path(texto).is_absolute():
        ruta = Path(texto)
    else:
        # Solo un nombre o unas palabras: lo buscamos en las carpetas permitidas.
        encontrados = _buscar(texto, carpetas=carpeta_valida)
        if not encontrados:
            return f"No encuentro ningún {que} que se llame '{texto}' en {', '.join(PERMITIDAS)}."
        if len(encontrados) > 1:
            lista = "; ".join(mostrar(r) for r in encontrados[:5])
            return f"Hay varios: {lista}. Pregunta al usuario cuál."
        ruta = encontrados[0]

    if not permitido(ruta):
        return f"No tengo permiso para mirar '{texto}'. Solo puedo leer en: {', '.join(PERMITIDAS)}."
    if not ruta.exists():
        return f"No existe '{mostrar(ruta)}'."
    if carpeta_valida != ruta.is_dir():
        return f"'{mostrar(ruta)}' es una {'carpeta' if ruta.is_dir() else 'archivo'}."
    return ruta


# ---------------------------------------------------------------- leer


def leer_texto(ruta: Path) -> str:
    """Todo el texto de un archivo (texto, PDF o Word). ValueError si no sabe leerlo."""
    extension = ruta.suffix.lower()
    if extension == ".pdf":
        from pypdf import PdfReader  # se importa aquí: solo hace falta con PDF

        paginas = PdfReader(ruta).pages
        return "\n\n".join(
            f"[Página {i}]\n{pagina.extract_text() or ''}"
            for i, pagina in enumerate(paginas, 1)
        )
    if extension == ".docx":
        from docx import Document

        documento = Document(ruta)
        lineas = [p.text for p in documento.paragraphs]
        for tabla in documento.tables:
            lineas += [" | ".join(c.text for c in fila.cells) for fila in tabla.rows]
        return "\n".join(lineas)
    if extension in EXTENSIONES_TEXTO or not extension:
        datos = ruta.read_bytes()
        for codificacion in (
            "utf-8-sig",
            "cp1252",
        ):  # cp1252: textos antiguos de Windows
            try:
                return datos.decode(codificacion)
            except UnicodeDecodeError:
                continue
        return datos.decode("utf-8", errors="replace")
    raise ValueError(
        f"no sé leer archivos {extension} (sí: texto, código, PDF y Word .docx)"
    )


def tamano(bytes_: int) -> str:
    for unidad in ("B", "KB", "MB", "GB"):
        if bytes_ < 1024 or unidad == "GB":
            return (
                f"{bytes_:.0f} {unidad}"
                if unidad == "B"
                else f"{bytes_:.1f} {unidad}".replace(".", ",")
            )
        bytes_ /= 1024
    return ""


def _describir(ruta: Path, solo_nombre: bool = False) -> str:
    """'Escritorio/apuntes.pdf (1,2 MB, cambiado el 03/10/2026)'."""
    datos = ruta.stat()
    fecha = datetime.fromtimestamp(datos.st_mtime).astimezone()  # hora local
    nombre = ruta.name if solo_nombre else mostrar(ruta)
    return f"{nombre} ({tamano(datos.st_size)}, cambiado el {fecha:%d/%m/%Y})"


# ---------------------------------------------------------------- herramientas


@herramienta
def buscar_archivos(texto: str) -> str:
    """Busca archivos del usuario por su nombre (en Documentos, Escritorio y Descargas). Úsala para "¿dónde tengo los apuntes de física?", "busca mis PDF de...".

    Args:
        texto: Parte del nombre del archivo, p. ej. "fisica", "factura" o ".pdf".
    """
    if not (texto or "").strip():
        return "Falta qué buscar."
    encontrados = _buscar(texto)
    if not encontrados:
        return f"No hay ningún archivo con '{texto}' en {', '.join(PERMITIDAS)}."
    # los más recientes primero
    encontrados.sort(key=lambda r: r.stat().st_mtime, reverse=True)
    lineas = [_describir(r) for r in encontrados[:MAX_RESULTADOS]]
    if len(encontrados) > MAX_RESULTADOS:
        lineas.append(f"... y {len(encontrados) - MAX_RESULTADOS} más.")
    return "\n".join(lineas)


@herramienta
def leer_archivo(ruta: str, parte: int = 1) -> str:
    """Lee un archivo del usuario (texto, código, PDF o Word) para resumirlo o responder sobre él. Solo lectura. Los largos van por partes.

    Args:
        ruta: La ruta que da buscar_archivos ("Escritorio/apuntes.txt") o, si no la sabes, una palabra del nombre ("factura"): la herramienta lo busca.
        parte: Qué parte leer (1 la primera). Pide la siguiente solo si hace falta.
    """
    archivo = resolver(ruta)
    if isinstance(archivo, str):
        return archivo
    try:
        texto = leer_texto(archivo)
    except ValueError as error:
        return f"No puedo leer {mostrar(archivo)}: {error}."
    except Exception as error:  # noqa: BLE001 (PDF roto, Word dañado...: lo contamos)
        return f"No puedo leer {mostrar(archivo)}: está dañado o protegido ({error})."
    if not texto.strip():
        return (
            f"{mostrar(archivo)} no tiene texto que pueda leer (¿es un PDF escaneado?)."
        )

    total = max(1, math.ceil(len(texto) / CARACTERES_POR_PARTE))
    try:
        parte = min(max(1, int(parte)), total)
    except (TypeError, ValueError):
        parte = 1
    trozo = texto[(parte - 1) * CARACTERES_POR_PARTE : parte * CARACTERES_POR_PARTE]
    cabecera = f"{mostrar(archivo)} (parte {parte} de {total}):\n"
    if parte < total:
        # No caben todas las partes a la vez en la memoria del modelo: que lo
        # diga en vez de resumir medio archivo como si fuera entero.
        pie = (
            f"\n[Esto es solo la parte {parte} de {total}. Si resumes, di que es "
            f"solo el principio. Lee la parte {parte + 1} solo si el usuario la pide.]"
        )
    else:
        pie = "\n[Fin del archivo.]"
    return cabecera + trozo + pie


@herramienta
def ver_carpeta(carpeta: str = "") -> str:
    """Lista lo que hay en una carpeta del usuario. Sin carpeta, dice qué carpetas puede mirar Echo.

    Args:
        carpeta: P. ej. "Descargas" o "Documentos/clase". Vacío ("") para ver las disponibles.
    """
    if not (carpeta or "").strip():
        return "Puedo mirar en: " + ", ".join(PERMITIDAS) + "."
    ruta = resolver(carpeta, carpeta_valida=True)
    if isinstance(ruta, str):
        return ruta
    elementos = [
        e for e in ruta.iterdir() if not e.name.startswith(".") and permitido(e)
    ]
    carpetas = sorted(
        (e for e in elementos if e.is_dir()), key=lambda e: e.name.lower()
    )
    archivos = sorted(
        (e for e in elementos if e.is_file()), key=lambda e: e.name.lower()
    )
    lineas = [f"[carpeta] {c.name}" for c in carpetas] + [
        _describir(a, solo_nombre=True) for a in archivos
    ]
    if not lineas:
        return f"{mostrar(ruta)} está vacía."
    if len(lineas) > 50:
        lineas = [*lineas[:50], f"... y {len(lineas) - 50} más."]
    return f"{mostrar(ruta)}:\n" + "\n".join(lineas)
