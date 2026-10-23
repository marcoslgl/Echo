"""Comandos de mis documentos (RAG).

/docs          qué documentos tiene indexados Echo
/docs reindex  ponerlo al día ahora (solo lo nuevo, lo cambiado y lo borrado)

Normalmente no hace falta /docs reindex: Echo se pone al día solo al abrirse
y antes de cada búsqueda.
"""

from rich.box import ROUNDED
from rich.table import Table

from echo import documentos
from echo.comandos import Contexto, comando


def _reindexar(ctx: Contexto) -> None:
    with ctx.consola.pensando("revisando tus documentos…"):
        try:
            resumen = documentos.sincronizar(avisar=ctx.consola.progreso)
        except Exception as error:  # noqa: BLE001 (Ollama cerrado...: se cuenta y se sigue)
            ctx.consola.error(f"No he podido indexar: {error}")
            return
    cambios = [f"{n} {que}" for que, n in resumen.items() if n and que != "errores"]
    if cambios:
        ctx.consola.exito("Índice al día: " + ", ".join(cambios) + ".")
    else:
        ctx.consola.exito("Índice al día: no había nada nuevo.")
    if resumen["errores"]:
        ctx.consola.info(f"{resumen['errores']} no se han podido leer (mira /docs).")


@comando(
    "/docs",
    "Documentos en los que busca Echo (reindex: ponerlos al día ya)",
    uso="[reindex]",
    opciones=["reindex"],
)
def _docs(ctx: Contexto, argumento: str) -> None:
    if argumento.lower() == "reindex":
        _reindexar(ctx)
        return
    if argumento:
        ctx.consola.error(f"No conozco «{argumento}». Usa /docs o /docs reindex.")
        return

    filas = documentos.indexados()
    if not filas:
        ctx.consola.info(
            "Todavía no hay nada indexado. Se hace solo al abrir Echo; "
            "o ahora con /docs reindex."
        )
        return
    tabla = Table(box=ROUNDED, border_style="tenue", header_style="titulo")
    tabla.add_column("Documento", style="texto")
    tabla.add_column("Fragmentos", justify="right", style="tenue")
    for ruta, trozos, error in filas:
        tabla.add_row(ruta, f"[error]{error}[/]" if error else str(trozos))
    ctx.consola.mostrar(tabla)
    total = sum(t for _, t, e in filas if not e)
    ctx.consola.info(
        f"{len(filas)} documentos, {total} fragmentos. Pregúntame por ellos: "
        "«¿qué decía la guía de MongoDB sobre conectarse?»"
    )
