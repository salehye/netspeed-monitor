# -*- coding: utf-8 -*-
"""لوحة الشبكة: نافذة منبثقة تعرض الاتصال، الاستخدام اليومي/الشهري،
الرسم البياني المباشر، وسجل آخر 7 أيام مع تصدير CSV وتصفير اليوم.
"""

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GdkPixbuf

from .chart import SpeedChart
from .format import fmt_bytes
from .i18n import _
from . import netinfo

GB = 1024.0 ** 3


def _icon_path():
    import os
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "data", "icons", "netspeed-monitor.svg")


def confirm_dialog(parent, text):
    """مربع حوار تأكيد نعم/لا. يعيد True عند الموافقة."""
    dlg = Gtk.MessageDialog(
        transient_for=parent,
        flags=Gtk.DialogFlags.MODAL,
        message_type=Gtk.MessageType.WARNING,
        buttons=Gtk.ButtonsType.YES_NO,
        text=text,
    )
    dlg.set_title(_("confirm"))
    resp = dlg.run()
    dlg.destroy()
    return resp == Gtk.ResponseType.YES


def info_dialog(parent, text):
    """مربع حوار معلومات."""
    dlg = Gtk.MessageDialog(
        transient_for=parent,
        flags=Gtk.DialogFlags.MODAL,
        message_type=Gtk.MessageType.INFO,
        buttons=Gtk.ButtonsType.OK,
        text=text,
    )
    dlg.set_title(_("info"))
    dlg.run()
    dlg.destroy()


def _val_text(nbytes):
    # LRM يضمن عرض "↓ 1.2 GB" بترتيب صحيح داخل نص RTL
    return "\u200e↓ %s" % fmt_bytes(nbytes)


def _val_text_up(nbytes):
    return "\u200e↑ %s" % fmt_bytes(nbytes)


class Dashboard(Gtk.Window):
    def __init__(self, ctx):
        super().__init__()
        self.ctx = ctx
        self.set_title(_("dashboard"))
        self.set_default_size(470, 680)
        self.set_position(Gtk.WindowPosition.CENTER)
        try:
            self.set_icon_from_file(_icon_path())
        except Exception:
            pass

        self._hb = Gtk.HeaderBar()
        self._hb.set_show_close_button(True)
        self._hb.set_title(_("app_name"))
        self._hb.set_subtitle(_("connection"))
        self.set_titlebar(self._hb)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        outer.set_margin_top(12)
        outer.set_margin_bottom(12)
        outer.set_margin_start(12)
        outer.set_margin_end(12)
        self.add(outer)

        # ---- بطاقة الاتصال ----
        card1 = self._card()
        outer.add(card1)
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        card1.add(row)
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_size(_icon_path(), 34, 34)
            row.add(Gtk.Image.new_from_pixbuf(pb))
        except Exception:
            pass
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.conn_title = Gtk.Label(xalign=0)
        self.conn_title.get_style_context().add_class("title-2")
        self.conn_sub = Gtk.Label(xalign=0)
        self.conn_sub.get_style_context().add_class("dim")
        v.add(self.conn_title)
        v.add(self.conn_sub)
        row.add(v)

        # ---- بطاقة الاستخدام ----
        card2 = self._card()
        outer.add(card2)
        grid = Gtk.Grid(column_spacing=30, row_spacing=8)
        card2.add(grid)

        t1 = Gtk.Label(label=_("today_usage"), xalign=0)
        t1.get_style_context().add_class("title-2")
        t2 = Gtk.Label(label=_("month_usage"), xalign=0)
        t2.get_style_context().add_class("title-2")
        grid.attach(t1, 0, 0, 1, 1)
        grid.attach(t2, 1, 0, 1, 1)

        self.today_dl = self._val_label("down")
        self.today_ul = self._val_label("up")
        self.month_dl = self._val_label("down")
        self.month_ul = self._val_label("up")
        grid.attach(self.today_dl, 0, 1, 1, 1)
        grid.attach(self.today_ul, 0, 2, 1, 1)
        grid.attach(self.month_dl, 1, 1, 1, 1)
        grid.attach(self.month_ul, 1, 2, 1, 1)

        self.cap_bar = Gtk.ProgressBar()
        self.cap_bar.set_show_text(True)
        self.cap_bar.set_no_show_all(True)
        grid.attach(self.cap_bar, 0, 3, 2, 1)
        self.cap_lbl = Gtk.Label(xalign=0)
        self.cap_lbl.get_style_context().add_class("dim")
        self.cap_lbl.set_no_show_all(True)
        grid.attach(self.cap_lbl, 0, 4, 2, 1)

        # ---- بطاقة الرسم البياني ----
        card3 = self._card()
        outer.add(card3)
        lbl3 = Gtk.Label(label=_("speed_chart_title"), xalign=0)
        lbl3.get_style_context().add_class("title-2")
        card3.add(lbl3)
        self.chart = SpeedChart(
            theme="dark" if self.ctx.cfg.get("theme") != "light" else "light",
            mode=self.ctx.cfg.get("unit_mode"),
        )
        card3.add(self.chart)

        # ---- بطاقة السجل ----
        card4 = self._card()
        outer.add(card4)
        lbl4 = Gtk.Label(label=_("history7"), xalign=0)
        lbl4.get_style_context().add_class("title-2")
        card4.add(lbl4)
        self.hist_grid = Gtk.Grid(column_spacing=20, row_spacing=6)
        card4.add(self.hist_grid)

        btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btns.set_margin_top(6)
        b1 = Gtk.Button.new_with_label(_("export_csv"))
        b1.connect("clicked", self._on_export)
        b2 = Gtk.Button.new_with_label(_("reset_today"))
        b2.connect("clicked", self._on_reset_today)
        btns.add(b1)
        btns.add(b2)
        card4.add(btns)

        self.connect("delete-event", self._on_delete)

        self.apply_theme()
        self._refresh_conn()
        self.refresh_history()

    # ---- بناء مساعد ----
    def _card(self):
        b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        b.get_style_context().add_class("card")
        return b

    def _val_label(self, cls):
        l = Gtk.Label(xalign=0)
        st = l.get_style_context()
        st.add_class("val")
        st.add_class(cls)
        return l

    # ---- المظهر ----
    def apply_theme(self):
        theme = "dark" if self.ctx.cfg.get("theme") != "light" else "light"
        st = self.get_style_context()
        st.remove_class("theme-dark")
        st.remove_class("theme-light")
        st.add_class("theme-" + theme)
        self.chart.set_theme(theme)
        self.chart.set_mode(self.ctx.cfg.get("unit_mode"))

    # ---- تحديث ----
    def _refresh_conn(self):
        t, title, detail = netinfo.connection_summary(self.ctx.monitor.interfaces)
        self.conn_title.set_text(title)
        self.conn_sub.set_text(detail)
        self._hb.set_subtitle(title)

    def refresh_history(self):
        grid = self.hist_grid
        for ch in grid.get_children():
            grid.remove(ch)
        headers = (_("date"), _("download"), _("upload"), _("total"))
        for col, htext in enumerate(headers):
            l = Gtk.Label(label=htext, xalign=0)
            l.get_style_context().add_class("dim")
            grid.attach(l, col, 0, 1, 1)
        rows = self.ctx.stats.last_days(7)
        if not rows:
            l = Gtk.Label(label=_("no_history"), xalign=0)
            l.get_style_context().add_class("dim")
            grid.attach(l, 0, 1, 4, 1)
        else:
            for r, (date, rx, tx) in enumerate(rows, start=1):
                cells = (
                    date,
                    "\u200e%s" % fmt_bytes(rx),
                    "\u200e%s" % fmt_bytes(tx),
                    "\u200e%s" % fmt_bytes(rx + tx),
                )
                for col, text in enumerate(cells):
                    grid.attach(Gtk.Label(label=text, xalign=0), col, r, 1, 1)
        grid.show_all()

    def update(self, mon):
        """تُستدعى كل ثانية من حلقة التطبيق."""
        if mon.ticks % 5 == 0:
            self._refresh_conn()
            self.refresh_history()
        t = self.ctx.stats.today()
        m = self.ctx.stats.month()
        self.today_dl.set_text(_val_text(t[0]))
        self.today_ul.set_text(_val_text_up(t[1]))
        self.month_dl.set_text(_val_text(m[0]))
        self.month_ul.set_text(_val_text_up(m[1]))
        self._update_cap(m[0] + m[1])
        self.chart.update(mon.rx_bps, mon.tx_bps)

    def _update_cap(self, month_bytes):
        cap = float(self.ctx.cfg.get("cap_gb") or 0)
        if cap <= 0:
            self.cap_bar.hide()
            self.cap_lbl.hide()
            return
        frac = max(0.0, min(1.0, month_bytes / (cap * GB)))
        cap_disp = int(cap) if cap == int(cap) else cap
        self.cap_bar.set_fraction(frac)
        self.cap_bar.set_text("%d٪" % int(frac * 100))
        self.cap_bar.show()
        self.cap_lbl.set_text(
            _("cap_bar_text").format(pct=int(frac * 100), cap=cap_disp)
        )
        self.cap_lbl.show()

    # ---- أحداث ----
    def _on_delete(self, *a):
        self.hide()
        return True

    def _on_export(self, *a):
        dlg = Gtk.FileChooserDialog(
            title=_("export_title"),
            transient_for=self,
            action=Gtk.FileChooserAction.SAVE,
        )
        dlg.add_buttons(
            _("cancel"), Gtk.ResponseType.CANCEL,
            _("save"), Gtk.ResponseType.ACCEPT,
        )
        dlg.set_current_name(_("csv_default_name"))
        dlg.set_do_overwrite_confirmation(True)
        resp = dlg.run()
        if resp == Gtk.ResponseType.ACCEPT:
            path = dlg.get_filename()
            dlg.destroy()
            try:
                n = self.ctx.stats.export_csv(path)
                info_dialog(self, _("exported").format(n=n, path=path))
            except OSError as e:
                info_dialog(self, str(e))
        else:
            dlg.destroy()

    def _on_reset_today(self, *a):
        if confirm_dialog(self, _("confirm_reset_today")):
            self.ctx.stats.reset_today()
            self.refresh_history()
            info_dialog(self, _("reset_done"))
