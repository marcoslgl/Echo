"""Comando /memory: lo que Echo recuerda de mí (de echo/memory.py).

Para añadir o quitar recuerdos se le pide a Echo: "recuerda que...",
"olvida lo de..." (olvidar pide confirmación).
"""

from rich.box import ROUNDED
from rich.table import Table

from echo import memory
from echo.commands import Contexto, comando


@comando("/memory", "Lo que Echo recuerda de ti entre conversaciones")
def _memory(ctx: Contexto, _argumento: str) -> None:
    recuerdos = memory.todos()
    if not recuerdos:
        ctx.consola.info(
            "Todavía no recuerdo nada de ti. Dime «recuerda que...» y lo guardo."
        )
        return
    tabla = Table(box=ROUNDED, border_style="tenue", header_style="titulo")
    tabla.add_column("Recuerdo", style="texto")
    tabla.add_column("Desde", style="tenue", no_wrap=True)
    for r in recuerdos:
        tabla.add_row(r.texto, f"{r.fecha:%d/%m/%Y}")
    ctx.consola.mostrar(tabla)
    ctx.consola.info(
        f"{len(recuerdos)} {'recuerdo' if len(recuerdos) == 1 else 'recuerdos'}. "
        "Para quitar uno: «olvida lo de...» (te pregunto antes)."
    )
