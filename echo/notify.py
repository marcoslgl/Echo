"""Avisos para cuando Echo me tiene que decir algo sin que yo pregunte
(recordatorios, temporizadores...): sonido y notificación de Windows.

La notificación se hace con PowerShell, que ya viene con Windows: no hace
falta instalar nada.
"""

import os
import subprocess
import sys

# Script de PowerShell que muestra una notificación de Windows. El título y
# el texto le llegan por variables de entorno y no pegados dentro del script:
# así un texto con comillas o símbolos raros no puede romperlo ni colar órdenes.
_SCRIPT_NOTIFICACION = r"""
[void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
[void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType = WindowsRuntime]
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml("<toast><visual><binding template='ToastGeneric'><text></text><text></text></binding></visual></toast>")
$t = $xml.GetElementsByTagName('text')
$t.Item(0).InnerText = $env:ECHO_TITULO
$t.Item(1).InnerText = $env:ECHO_TEXTO
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show(
    [Windows.UI.Notifications.ToastNotification]::new($xml))
"""


def notificar(titulo: str, texto: str) -> None:
    """Sonido + notificación de Windows. No espera: Echo sigue a lo suyo."""
    if sys.platform != "win32":
        return
    import winsound  # solo existe en Windows

    winsound.MessageBeep(winsound.MB_ICONASTERISK)
    entorno = {**os.environ, "ECHO_TITULO": titulo, "ECHO_TEXTO": texto}
    subprocess.Popen(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            _SCRIPT_NOTIFICACION,
        ],
        env=entorno,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,  # sin ventana negra
    )
