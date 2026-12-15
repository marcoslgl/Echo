"""Comandos de mis documentos (RAG).

/docs          qué documentos tiene indexados Echo
/docs reindex  ponerlo al día ahora (solo lo nuevo, lo cambiado y lo borrado)

Normalmente no hace falta /docs reindex: Echo se pone al día solo al abrirse
y antes de cada búsqueda.
"""

from collections import Counter
from pathlib import PurePosixPath

from rich.box import ROUNDED
from rich.table import Table

from echo import documents
from echo.commands import Context, command

# Hasta cuántos documentos sin texto se listan uno a uno en /docs.
MAX_LISTADOS = 5


def _reindexar(ctx: Context) -> None:
    with ctx.console.thinking("revisando tus documentos…"):
        try:
            resumen = documents.sincronizar(avisar=ctx.console.progress)
        except Exception as error:  # noqa: BLE001 (Ollama cerrado...: se cuenta y se sigue)
            ctx.console.error(f"No he podido indexar: {error}")
            return
    cambios = [f"{n} {que}" for que, n in resumen.items() if n and que != "errores"]
    if cambios:
        ctx.console.success("Índice al día: " + ", ".join(cambios) + ".")
    else:
        ctx.console.success("Índice al día: no había nada nuevo.")
    if resumen["errores"]:
        ctx.console.info(f"{resumen['errores']} no se han podido leer (mira /docs).")


@command("/docs", options=["reindex"])
def _docs(ctx: Context, argumento: str) -> None:
    if argumento.lower() == "reindex":
        _reindexar(ctx)
        return
    if argumento:
        ctx.console.error(f"No conozco «{argumento}». Usa /docs o /docs reindex.")
        return

    filas = documents.indexados()
    if not filas:
        ctx.console.info(
            "Todavía no hay nada indexado. Se hace solo al abrir Echo; "
            "o ahora con /docs reindex."
        )
        return
    buenos = [f for f in filas if not f[2]]
    sin_nada = [f for f in filas if f[2]]
    # Pocos sin texto: se listan. Muchos (datos de práctica...): una línea
    # de resumen, para que no entierren los apuntes de verdad.
    listar = buenos + (sin_nada if len(sin_nada) <= MAX_LISTADOS else [])

    tabla = Table(box=ROUNDED, border_style="muted", header_style="title")
    tabla.add_column("Documento", style="text")
    tabla.add_column("Fragmentos", justify="right", style="muted")
    for ruta, trozos, error in listar:
        tabla.add_row(ruta, f"[error]{error}[/]" if error else str(trozos))
    ctx.console.show(tabla)

    if len(sin_nada) > MAX_LISTADOS:
        # La carpeta donde hay más, para saber qué excluir.
        carpetas = Counter(str(PurePosixPath(ruta).parent) for ruta, _, _ in sin_nada)
        carpeta, cuantos = carpetas.most_common(1)[0]
        ctx.console.info(
            f"Y {len(sin_nada)} sin texto útil (no se listan; {cuantos} en {carpeta}). "
            "Si son datos de práctica, puedes excluir su carpeta en "
            "config.local.yaml (documentos: excluir)."
        )
    total = sum(t for _, t, _ in buenos)
    ctx.console.info(
        f"{len(buenos)} documentos, {total} fragmentos. Pregúntame por ellos: "
        "«¿qué decía la guía de MongoDB sobre conectarse?»"
    )
