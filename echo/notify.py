"""Alerts for when Echo has to tell the user something without being asked
(reminders, timers...): a sound and a Windows notification.

The notification uses PowerShell, which comes with Windows: nothing to install.
"""

import os
import subprocess
import sys

# PowerShell script that shows a Windows notification. The title and the text
# arrive through environment variables instead of being pasted into the script:
# that way a text with quotes or odd symbols can't break it or sneak in commands.
_NOTIFICATION_SCRIPT = r"""
[void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
[void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom, ContentType = WindowsRuntime]
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml("<toast><visual><binding template='ToastGeneric'><text></text><text></text></binding></visual></toast>")
$t = $xml.GetElementsByTagName('text')
$t.Item(0).InnerText = $env:ECHO_TITLE
$t.Item(1).InnerText = $env:ECHO_TEXT
$app = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show(
    [Windows.UI.Notifications.ToastNotification]::new($xml))
"""


def notify(title: str, text: str) -> None:
    """Sound + Windows notification. It doesn't wait: Echo carries on."""
    if sys.platform != "win32":
        return
    import winsound  # only exists on Windows

    winsound.MessageBeep(winsound.MB_ICONASTERISK)
    environment = {**os.environ, "ECHO_TITLE": title, "ECHO_TEXT": text}
    subprocess.Popen(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            _NOTIFICATION_SCRIPT,
        ],
        env=environment,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,  # no black window
    )
