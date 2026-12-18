# -*- coding: utf-8 -*-
"""المؤشر العلوي (AppIndicator) مع بديل Gtk.StatusIcon على X11.

يعرض الأيقونة في شريط GNOME العلوي مع تسمية حية مثل:
    ↓ 1.2 MB/s  ↑ 320 KB/s
وإذا لم تتوفر إضافة AppIndicator يلجأ إلى Gtk.StatusIcon (يعمل على X11).
"""

import os

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk

from .i18n import _
from .format import fmt_speed
from .dashboard import confirm_dialog, info_dialog


def _icon_path():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "data", "icons", "netspeed-monitor.svg")


class Tray(object):
    def __init__(self, ctx):
        self.ctx = ctx
        self.indicator = None
        self.status_icon = None
        self._pause_item = None
        self._widget_item = None
        self.menu = self._build_menu()
        self._setup()

    # ---- الإعداد ----
    def _setup(self):
        icon = _icon_path()
        if not os.path.exists(icon):
            icon = "netspeed-monitor"
        for name in ("AyatanaAppIndicator3", "AppIndicator3"):
            try:
                gi.require_version(name, "0.1")
                mod = __import__("gi.repository." + name, fromlist=[name])
                ind = mod.Indicator.new(
                    "netspeed-monitor", icon, mod.IndicatorCategory.APPLICATION_STATUS
                )
                ind.set_status(mod.IndicatorStatus.ACTIVE)
                ind.set_menu(self.menu)
                try:
                    ind.set_title(_("app_name"))
                except AttributeError:
                    pass
                self.indicator = ind
                return
            except (ValueError, ImportError, AttributeError):
                continue
        # بديل: أيقونة صينية النظام (X11 فقط)
        try:
            si = Gtk.StatusIcon.new_from_file(icon)
            si.set_tooltip_text(_("app_name"))
            si.connect("activate", lambda *a: self.ctx.show_dashboard())
            si.connect("popup-menu", self._on_status_popup)
            self.status_icon = si
        except Exception:
            self.status_icon = None

    def _on_status_popup(self, icon, button, activate_time):
        self.menu.popup(
            None, None, Gtk.StatusIcon.position_menu, icon, button, activate_time
        )

    # ---- القائمة ----
    def _build_menu(self):
        m = Gtk.Menu.new()

        mi_dash = Gtk.MenuItem.new_with_label(_("dashboard"))
        mi_dash.connect("activate", lambda *a: self.ctx.show_dashboard())
        m.append(mi_dash)

        mi_set = Gtk.MenuItem.new_with_label(_("settings"))
        mi_set.connect("activate", lambda *a: self.ctx.open_settings())
        m.append(mi_set)

        m.append(Gtk.SeparatorMenuItem())

        self._pause_item = Gtk.MenuItem.new_with_label(_("pause"))
        self._pause_item.connect("activate", lambda *a: self.ctx.toggle_pause())
        m.append(self._pause_item)

        mi_rt = Gtk.MenuItem.new_with_label(_("reset_today"))
        mi_rt.connect("activate", self._on_reset_today)
        m.append(mi_rt)

        m.append(Gtk.SeparatorMenuItem())

        self._widget_item = Gtk.MenuItem.new_with_label(_("hide_widget"))
        self._widget_item.connect("activate", lambda *a: self.ctx.toggle_widget())
        m.append(self._widget_item)

        mi_quit = Gtk.MenuItem.new_with_label(_("quit"))
        mi_quit.connect("activate", lambda *a: self.ctx.quit_app())
        m.append(mi_quit)

        m.show_all()
        return m

    # ---- تحديث حي ----
    def update(self, mon):
        mode = self.ctx.cfg.get("unit_mode")
        if self.ctx.paused:
            txt = _("pause")
        else:
            txt = "↓ %s  ↑ %s" % (
                fmt_speed(mon.rx_bps, mode),
                fmt_speed(mon.tx_bps, mode),
            )
        if self.indicator is not None:
            try:
                self.indicator.set_label(txt, "")
            except Exception:
                pass
        elif self.status_icon is not None:
            self.status_icon.set_tooltip_text(txt)

    def refresh_labels(self):
        """حدّث نصوص القائمة بعد تغيّر الحالة (إيقاف/عنصر عائم)."""
        if self._pause_item is not None:
            self._pause_item.get_child().set_text(
                _("resume") if self.ctx.paused else _("pause")
            )
        if self._widget_item is not None:
            visible = bool(self.ctx.widget and self.ctx.widget.get_visible())
            self._widget_item.get_child().set_text(
                _("show_widget") if not visible else _("hide_widget")
            )

    # ---- معالجات ----
    def _on_reset_today(self, *a):
        if confirm_dialog(None, _("confirm_reset_today")):
            self.ctx.stats.reset_today()
            info_dialog(None, _("reset_done"))
