# -*- coding: utf-8 -*-
"""العنصر العائم: نافذة شفافة دائمًا فوق النوافذ تعرض السرعات لحظيًا.

- نقرة واحدة (دون سحب) تفتح لوحة الشبكة.
- سحب بالفأرة يحرّك العنصر، ويُحفظ الموضع تلقائيًا.
- عجلة الفأرة تبدّل وحدات السرعة KB/s ↔ Kbps.
- نقر يمين يفتح قائمة (لوحة، إعدادات، البقاء فوق النوافذ، إخفاء، إنهاء).
- خفوت تلقائي بعد 5 ثوانٍ من السكون (اختياري من الإعدادات).

ملاحظة: على Wayland لا تسمح المنصة بتحريك النوافذ برمجيًا، فالسحب قد لا
يعمل؛ على X11 (الجلسة الافتراضية في أوبونتو 20.04/22.04) يعمل بالكامل.
"""

import math
import time

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Gdk, GLib, Pango, PangoCairo
import cairo

from .format import fmt_speed, fmt_bytes
from .i18n import _

THEMES = {
    "dark": {
        "bg": (0.07, 0.08, 0.11),
        "border": (1.0, 1.0, 1.0),
        "down": (0.42, 0.69, 0.95),
        "up": (0.97, 0.68, 0.30),
    },
    "light": {
        "bg": (0.99, 0.99, 0.99),
        "border": (0.0, 0.0, 0.0),
        "down": (0.11, 0.44, 0.85),
        "up": (0.90, 0.38, 0.0),
    },
}


class FloatWidget(Gtk.Window):
    WIDTH = 244
    HEIGHT = 44

    def __init__(self, ctx):
        super().__init__(type=Gtk.WindowType.TOPLEVEL)
        self.ctx = ctx
        cfg = ctx.cfg

        self.set_title(_("app_name"))
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_type_hint(Gdk.WindowTypeHint.UTILITY)
        self.set_accept_focus(False)
        self.set_keep_above(bool(cfg.get("keep_above")))
        self.set_default_size(self.WIDTH, self.HEIGHT)
        self.set_size_request(self.WIDTH, self.HEIGHT)
        self.set_direction(Gtk.TextDirection.LTR)   # نص السرعات LTR
        self.set_tooltip_text(_("widget_hint"))

        # شفافية حقيقية إن توفرت
        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        self._has_rgba = bool(visual and screen.is_composited())
        if self._has_rgba:
            self.set_visual(visual)
        self.set_app_paintable(True)

        self.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
            | Gdk.EventMask.ENTER_NOTIFY_MASK
            | Gdk.EventMask.LEAVE_NOTIFY_MASK
            | Gdk.EventMask.SCROLL_MASK
        )

        self.connect("draw", self._on_draw)
        self.connect("button-press-event", self._on_press)
        self.connect("button-release-event", self._on_release)
        self.connect("motion-notify-event", self._on_motion)
        self.connect("enter-notify-event", self._on_enter)
        self.connect("leave-notify-event", self._on_leave)
        self.connect("scroll-event", self._on_scroll)
        self.connect("realize", self._on_realize)

        # حالة الخفوت
        self._alpha = 1.0
        self._alpha_target = 1.0
        self._hover = False
        self._last_active = time.monotonic()
        self._press = None
        self._moved = False

        self._rx = 0.0
        self._tx = 0.0

        GLib.timeout_add(120, self._fade_tick)
        GLib.timeout_add(1000, self._idle_tick)

    # ---- موضع ----
    def _on_realize(self, *a):
        x = int(self.ctx.cfg.get("widget_x") or -1)
        y = int(self.ctx.cfg.get("widget_y") or -1)
        screen = Gdk.Screen.get_default()
        sw, sh = screen.get_width(), screen.get_height()
        if x < 0 or x > sw - self.WIDTH:
            x = sw - self.WIDTH - 24
        if y < 0 or y > sh - self.HEIGHT:
            y = 64
        self.move(x, y)

    # ---- رسم ----
    @staticmethod
    def _rounded(cr, x, y, w, h, r):
        cr.new_sub_path()
        cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0)
        cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2.0)
        cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
        cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2.0)
        cr.close_path()

    def _layout(self, cr, text):
        lay = PangoCairo.create_layout(cr)
        lay.set_text(text, -1)
        fd = Pango.FontDescription("Sans 9")
        lay.set_font_description(fd)
        return lay

    def _on_draw(self, w, cr):
        alloc = self.get_allocation()
        W, H = alloc.width, alloc.height
        th = THEMES["dark" if self.ctx.cfg.get("theme") != "light" else "light"]

        if self._has_rgba:
            cr.set_source_rgba(0, 0, 0, 0)
            cr.set_operator(cairo.Operator.SOURCE)
            cr.paint()
            cr.set_operator(cairo.Operator.OVER)
            alpha = self._alpha
            bg_alpha = 0.82 * alpha
        else:
            alpha = 1.0
            bg_alpha = 1.0

        self._rounded(cr, 0.5, 0.5, W - 1, H - 1, 13)
        cr.set_source_rgba(th["bg"][0], th["bg"][1], th["bg"][2], bg_alpha)
        cr.fill_preserve()
        cr.set_source_rgba(th["border"][0], th["border"][1], th["border"][2], 0.16 * alpha)
        cr.set_line_width(1.0)
        cr.stroke()

        mode = self.ctx.cfg.get("unit_mode")
        lay1 = self._layout(cr, "↓ %s" % fmt_speed(self._rx, mode))
        lay2 = self._layout(cr, "↑ %s" % fmt_speed(self._tx, mode))
        w1 = lay1.get_pixel_size()[0]
        h1 = lay1.get_pixel_size()[1]
        w2 = lay2.get_pixel_size()[0]
        gap = 16
        x = (W - (w1 + gap + w2)) / 2.0
        y = (H - h1) / 2.0

        cr.set_source_rgba(th["down"][0], th["down"][1], th["down"][2], alpha)
        cr.move_to(x, y)
        PangoCairo.show_layout(cr, lay1)
        cr.set_source_rgba(th["up"][0], th["up"][1], th["up"][2], alpha)
        cr.move_to(x + w1 + gap, y)
        PangoCairo.show_layout(cr, lay2)
        return False

    # ---- تفاعل ----
    def _on_press(self, w, ev):
        self._last_active = time.monotonic()
        if ev.button == 3:
            self._open_menu(ev)
            return False
        if ev.button == 1:
            wx, wy = self.get_position()
            self._press = (ev.x_root, ev.y_root, wx, wy)
            self._moved = False
            return True
        return False

    def _on_motion(self, w, ev):
        self._last_active = time.monotonic()
        if self._press and (ev.state & Gdk.ModifierType.BUTTON1_MASK):
            px, py, wx, wy = self._press
            dx = ev.x_root - px
            dy = ev.y_root - py
            if abs(dx) > 3 or abs(dy) > 3:
                self._moved = True
            self.move(int(wx + dx), int(wy + dy))
            return True
        return False

    def _on_release(self, w, ev):
        if ev.button == 1 and self._press is not None:
            self._press = None
            if self._moved:
                x, y = self.get_position()
                self.ctx.cfg.set("widget_x", int(x))
                self.ctx.cfg.set("widget_y", int(y))
            else:
                self.ctx.show_dashboard()
        return False

    def _on_scroll(self, w, ev):
        mode = self.ctx.cfg.get("unit_mode")
        self.ctx.cfg.set("unit_mode", "Kbps" if mode == "KB/s" else "KB/s")
        return True

    def _on_enter(self, w, ev):
        self._hover = True
        self._last_active = time.monotonic()
        return False

    def _on_leave(self, w, ev):
        self._hover = False
        return False

    # ---- خفوت تلقائي ----
    def _idle_tick(self):
        if not self.ctx.cfg.get("autohide"):
            self._alpha_target = 1.0
            return True
        idle = (not self._hover) and (time.monotonic() - self._last_active > 5.0)
        self._alpha_target = 0.35 if idle else 1.0
        return True

    def _fade_tick(self):
        if abs(self._alpha - self._alpha_target) > 0.02:
            self._alpha += (self._alpha_target - self._alpha) * 0.25
            try:
                self.set_opacity(self._alpha)
            except Exception:
                pass
            self.queue_draw()
        return True

    # ---- تحديث من المراقب ----
    def update(self, mon):
        self._rx = mon.rx_bps
        self._tx = mon.tx_bps
        self.queue_draw()
        if mon.ticks % 10 == 0:
            t = self.ctx.stats.today()
            m = self.ctx.stats.month()
            self.set_tooltip_text(
                _("tooltip_today_month").format(
                    t=fmt_bytes(t[0] + t[1]), m=fmt_bytes(m[0] + m[1])
                )
            )

    def apply_settings(self):
        self.set_keep_above(bool(self.ctx.cfg.get("keep_above")))

    # ---- القائمة ----
    def _open_menu(self, ev):
        m = Gtk.Menu.new()
        m.set_direction(Gtk.TextDirection.RTL)

        mi = Gtk.MenuItem.new_with_label(_("dashboard"))
        mi.connect("activate", lambda *a: self.ctx.show_dashboard())
        m.append(mi)

        mi = Gtk.MenuItem.new_with_label(_("settings"))
        mi.connect("activate", lambda *a: self.ctx.open_settings())
        m.append(mi)

        m.append(Gtk.SeparatorMenuItem())

        chk = Gtk.CheckMenuItem.new_with_label(_("keep_above"))
        chk.set_active(bool(self.ctx.cfg.get("keep_above")))
        chk.connect("toggled", self._on_toggle_above)
        m.append(chk)

        m.append(Gtk.SeparatorMenuItem())

        mi = Gtk.MenuItem.new_with_label(_("hide_widget"))
        mi.connect("activate", lambda *a: self.ctx.toggle_widget())
        m.append(mi)

        mi = Gtk.MenuItem.new_with_label(_("quit"))
        mi.connect("activate", lambda *a: self.ctx.quit_app())
        m.append(mi)

        m.show_all()
        m.popup_at_pointer(ev)

    def _on_toggle_above(self, chk):
        active = bool(chk.get_active())
        self.ctx.cfg.set("keep_above", active)
        self.set_keep_above(active)
