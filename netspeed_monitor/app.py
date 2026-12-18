# -*- coding: utf-8 -*-
"""تجميع التطبيق: Gtk.Application + سياق مشترك + الحلقة الرئيسية."""

import signal
import time

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk, GLib

from . import __version__
from .i18n import _
from .config import Config
from .monitor import NetMonitor
from .stats import Stats
from .tray import Tray
from .widget import FloatWidget
from .dashboard import Dashboard
from .settings_dialog import SettingsDialog
from . import notify, autostart
from .format import fmt_bytes

GB = 1024.0 ** 3

_CSS = """
.theme-dark { background-color: #1a1d23; color: #e8eaed; }
.theme-light { background-color: #f6f5f4; color: #241f31; }
.card { border-radius: 14px; padding: 14px; }
.theme-dark .card { background-color: rgba(255,255,255,0.055); border: 1px solid rgba(255,255,255,0.07); }
.theme-light .card { background-color: #ffffff; border: 1px solid rgba(0,0,0,0.08); }
.title-2 { font-size: 15px; font-weight: 700; }
.theme-dark .dim { color: #9aa0a8; }
.theme-light .dim { color: #5f6672; }
.theme-dark .down { color: #6ab0f3; }
.theme-light .down { color: #1c71d8; }
.theme-dark .up { color: #f7ad4c; }
.theme-light .up { color: #e66100; }
headerbar { background-image: none; }
"""


def install_css():
    """حمّل أنماط CSS (مظهر على طراز GTK4/libadwaita) مرة واحدة."""
    prov = Gtk.CssProvider()
    prov.load_from_data(_CSS.encode("utf-8"))
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
    )


class AppContext(object):
    """حاوية تُمرَّر لكل مكونات الواجهة (بديل خفيف عن الاعتماد المتبادل)."""

    def __init__(self, app):
        self.app = app
        self.cfg = Config()
        self.stats = Stats()
        self.monitor = NetMonitor(self.cfg.get("interfaces"))
        self.tray = None
        self.widget = None
        self.dashboard = None
        self.paused = False

    # ---- إجراءات الواجهة ----
    def show_dashboard(self):
        if self.dashboard is None:
            self.dashboard = Dashboard(self)
            self.dashboard.update(self.monitor)
        self.dashboard.show_all()
        self.dashboard.present()
        if self.tray:
            self.tray.refresh_labels()

    def open_settings(self):
        dlg = SettingsDialog(self)
        dlg.run()
        dlg.destroy()

    def toggle_pause(self):
        self.paused = not self.paused
        if self.tray:
            self.tray.refresh_labels()
        return self.paused

    def reset_month(self, parent=None):
        from .dashboard import confirm_dialog, info_dialog
        if confirm_dialog(parent, _("confirm_reset_month")):
            self.stats.reset_month()
            info_dialog(parent, _("reset_done"))

    def toggle_widget(self):
        if self.widget is not None and self.widget.get_visible():
            self.widget.hide()
            self.cfg.set("show_widget", False)
        else:
            if self.widget is None:
                self.widget = FloatWidget(self)
            self.widget.apply_settings()
            self.widget.show_all()
            self.cfg.set("show_widget", True)
        if self.tray:
            self.tray.refresh_labels()

    def quit_app(self):
        self.app.quit()

    def apply_settings(self):
        """طبّق الإعدادات المحفوظة حديثًا على المكونات الحية."""
        self.monitor.set_interfaces(self.cfg.get("interfaces"))
        if self.cfg.get("show_widget"):
            if self.widget is None:
                self.widget = FloatWidget(self)
            self.widget.apply_settings()
            self.widget.show_all()
        elif self.widget is not None:
            self.widget.hide()
        if self.dashboard is not None:
            self.dashboard.apply_theme()
        try:
            self.stats.cleanup(self.cfg.get("retention_days"))
        except Exception:
            pass


class NetMonApp(Gtk.Application):
    def __init__(self, show_dashboard=True):
        super().__init__(application_id="io.github.netspeed.monitor")
        self._show_dashboard_at_start = show_dashboard
        self.ctx = None
        self._css_done = False
        self._month_bytes = None
        self._cap_ticks = 0

    # ---- دورة حياة ----
    def do_startup(self):
        Gtk.Application.do_startup(self)

    def do_activate(self):
        if self.ctx is None:
            self._build()
        if self._show_dashboard_at_start:
            self.ctx.show_dashboard()

    def _build(self):
        if not self._css_done:
            install_css()
            self._css_done = True

        self.ctx = AppContext(self)
        self.ctx.tray = Tray(self.ctx)

        if self.ctx.cfg.get("show_widget"):
            self.ctx.widget = FloatWidget(self.ctx)
            self.ctx.widget.show_all()

        # نبضة القراءة من /proc/net/dev كل ثانية
        interval = float(self.ctx.cfg.get("interval") or 1.0)
        GLib.timeout_add(int(interval * 1000), self._tick)
        GLib.timeout_add_seconds(3600, self._hourly)

        # إغلاق نظيف عند الإشارات
        try:
            GLib.unix_signal_add(
                GLib.PRIORITY_DEFAULT, int(signal.SIGINT), self._on_signal, None
            )
            GLib.unix_signal_add(
                GLib.PRIORITY_DEFAULT, int(signal.SIGTERM), self._on_signal, None
            )
        except Exception:
            pass

        # تنظيف أولي للسجلات القديمة
        try:
            self.ctx.stats.cleanup(self.ctx.cfg.get("retention_days"))
        except Exception:
            pass

        # تطبيق بلا نوافذ (شريط + عنصر عائم فقط) لا يجب أن يُغلق
        self.hold()

    def _tick(self):
        ctx = self.ctx
        mon = ctx.monitor
        mon.tick()
        if not ctx.paused:
            ctx.stats.add(mon.deltas)
        ctx.tray.update(mon)
        if ctx.widget and ctx.widget.get_visible():
            ctx.widget.update(mon)
        if ctx.dashboard and ctx.dashboard.get_visible():
            ctx.dashboard.update(mon)
        self._cap_check()
        return True

    def _hourly(self):
        try:
            self.ctx.stats.cleanup(self.ctx.cfg.get("retention_days"))
        except Exception:
            pass
        return True

    # ---- تنبيهات الحد الشهري (80% / 100%) ----
    def _cap_check(self):
        cap = float(self.ctx.cfg.get("cap_gb") or 0)
        if cap <= 0:
            return
        self._cap_ticks += 1
        if self._month_bytes is None or self._cap_ticks >= 10:
            rx, tx = self.ctx.stats.month()
            self._month_bytes = rx + tx
            self._cap_ticks = 0
        limit = cap * GB
        pct = self._month_bytes / limit if limit > 0 else 0.0
        ym = time.strftime("%Y-%m")
        cap_disp = int(cap) if cap == int(cap) else cap
        if pct >= 1.0 and not self.ctx.stats.get_meta("cap100:%s" % ym):
            notify.send(self, _("cap80_title"), _("cap100_body").format(cap=cap_disp))
            self.ctx.stats.set_meta("cap100:%s" % ym, "1")
        elif pct >= 0.8 and not self.ctx.stats.get_meta("cap80:%s" % ym):
            notify.send(self, _("cap80_title"), _("cap80_body").format(cap=cap_disp))
            self.ctx.stats.set_meta("cap80:%s" % ym, "1")

    def _on_signal(self, *a):
        self.quit()
        return False

    def do_shutdown(self):
        if self.ctx is not None:
            try:
                self.ctx.cfg.save()
                self.ctx.stats.close()
            except Exception:
                pass
        Gtk.Application.do_shutdown(self)


USAGE = """مراقب سرعة الشبكة — Net Speed Monitor

الاستخدام:
  netmon               فتح التطبيق (أو إحضار النافذة إن كان يعمل)
  netmon --background  بدء في الخلفية دون فتح اللوحة (للإقلاع التلقائي)
  netmon --version     إظهار الإصدار
  netmon --help        هذه المساعدة
"""


def main(argv=None):
    argv = list(argv or [])
    if "--version" in argv or "-v" in argv:
        print("netspeed-monitor %s" % __version__)
        return 0
    if "--help" in argv or "-h" in argv:
        print(USAGE)
        return 0
    # واجهة عربية RTL كاملة
    Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
    show_dash = "--background" not in argv
    app = NetMonApp(show_dashboard=show_dash)
    return app.run([])
