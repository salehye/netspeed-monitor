# -*- coding: utf-8 -*-
"""إرسال إشعارات سطح المكتب (Gio.Notification ثم notify-send كبديل)."""

import shutil
import subprocess


def send(app, title, body):
    """أرسل إشعارًا عبر كائن التطبيق، أو عبر notify-send عند الفشل."""
    try:
        from gi.repository import Gio
        n = Gio.Notification.new(title)
        n.set_body(body)
        app.send_notification("netspeed-monitor", n)
        return
    except Exception:
        pass
    try:
        if shutil.which("notify-send"):
            subprocess.Popen(
                ["notify-send", "-a", "مراقب سرعة الشبكة", title, body],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
    except Exception:
        pass
