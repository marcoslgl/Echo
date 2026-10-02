"""Carga la configuración de Echo.

Primero lee config.yaml (valores por defecto, se sube a git) y después,
si existe, config.local.yaml (mis datos, no se sube). Lo que haya en el
archivo local sustituye a lo del archivo por defecto.
"""

from pathlib import Path

import yaml

# Carpeta raíz del proyecto: la que contiene la carpeta "echo/".
# Así funciona aunque ejecutes main.py desde otra carpeta.
RAIZ = Path(__file__).resolve().parent.parent


def _leer_yaml(ruta: Path) -> dict:
    """Lee un archivo YAML y devuelve su contenido como diccionario."""
    if not ruta.exists():
        return {}
    with ruta.open(encoding="utf-8") as f:
        # Un archivo vacío devuelve None; lo convertimos en {}.
        return yaml.safe_load(f) or {}


def _mezclar(base: dict, encima: dict) -> dict:
    """Combina dos diccionarios. Los valores de 'encima' ganan.

    Si un valor es a su vez un diccionario (por ejemplo "usuario"), se
    mezcla por dentro en vez de reemplazarlo entero. Así en config.local.yaml
    basta con poner "usuario: nombre: ..." sin repetir el idioma.
    """
    resultado = dict(base)
    for clave, valor in encima.items():
        if isinstance(valor, dict) and isinstance(resultado.get(clave), dict):
            resultado[clave] = _mezclar(resultado[clave], valor)
        else:
            resultado[clave] = valor
    return resultado


def cargar_config() -> dict:
    """Devuelve la configuración completa ya mezclada."""
    por_defecto = _leer_yaml(RAIZ / "config.yaml")
    local = _leer_yaml(RAIZ / "config.local.yaml")
    return _mezclar(por_defecto, local)
