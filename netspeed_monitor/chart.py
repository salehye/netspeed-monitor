# -*- coding: utf-8 -*-
"""رسم بياني مباشر خفيف (QPainter-like عبر cairo) لسرعات التنزيل/الرفع."""

import math
from collections import deque

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("PangoCairo", "1.0")
from gi.repository import Gtk, Pango, PangoCairo
import cairo

from .format import fmt_speed

THEME_COLORS = {
    "dark": {
        "text": (0.86, 0.88, 0.91, 1.0),
        "grid": (1.0, 1.0, 1.0, 0.07),
        "down": (0.416, 0.69, 0.953),
        "up": (0.97, 0.68, 0.30),
    },
    "light": {
        "text": (0.16, 0.19, 0.25, 1.0),
        "grid": (0.0, 0.0, 0.0, 0.10),
        "down": (0.11, 0.44, 0.85),
        "up": (0.90, 0.38, 0.0),
    },
}


class SpeedChart(Gtk.DrawingArea):
    """مخطط زمني لآخر دقيقتين (عينة كل ثانية) بمقياس رأسي تلقائي «لطيف»."""

    def __init__(self, maxlen=120, theme="dark", mode="KB/s"):
        super().__init__()
        self.maxlen = maxlen
        self.theme = theme if theme in THEME_COLORS else "dark"
        self.mode = mode if mode in ("KB/s", "Kbps") else "KB/s"
        self.rx = deque(maxlen=maxlen)
        self.tx = deque(maxlen=maxlen)
        self.cur_rx = 0.0
        self.cur_tx = 0.0
        self.set_size_request(-1, 150)
        self.set_direction(Gtk.TextDirection.LTR)
        self.connect("draw", self._on_draw)

    # ---- واجهة عامة ----
    def set_theme(self, theme):
        self.theme = theme if theme in THEME_COLORS else "dark"
        self.queue_draw()

    def set_mode(self, mode):
        self.mode = mode if mode in ("KB/s", "Kbps") else "KB/s"

    def update(self, rx_bps, tx_bps):
        self.rx.append(max(0.0, rx_bps))
        self.tx.append(max(0.0, tx_bps))
        self.cur_rx = max(0.0, rx_bps)
        self.cur_tx = max(0.0, tx_bps)
        self.queue_draw()

    def seed(self, points):
        """املأ المخزن ببيانات جاهزة (للاختبار/لقطات الشاشة)."""
        for rx, tx in points:
            self.rx.append(max(0.0, rx))
            self.tx.append(max(0.0, tx))
        if self.rx:
            self.cur_rx = self.rx[-1]
            self.cur_tx = self.tx[-1]

    # ---- الرسم ----
    @staticmethod
    def _nice_ceil(x):
        if x <= 0:
            return 1.0
        exp = 10.0 ** math.floor(math.log10(x))
        m = x / exp
        for f in (1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
            if m <= f:
                return f * exp
        return 10.0 * exp

    def _layout(self, cr, text, size):
        lay = PangoCairo.create_layout(cr)
        lay.set_text(text, -1)
        fd = Pango.FontDescription("Sans %d" % size)
        lay.set_font_description(fd)
        return lay

    def _on_draw(self, w, cr):
        alloc = self.get_allocation()
        W, H = alloc.width, alloc.height
        c = THEME_COLORS[self.theme]

        pad_l, pad_r, pad_t, pad_b = 10, 72, 12, 8
        plot_w = max(W - pad_l - pad_r, 10)
        plot_h = max(H - pad_t - pad_b, 10)

        peak = 100 * 1024.0
        if self.rx:
            peak = max(peak, max(self.rx), max(self.tx))
        y_max = self._nice_ceil(peak)

        # الشبكة الأفقية
        cr.set_line_width(1.0)
        for i in range(1, 5):
            y = pad_t + plot_h * i / 5.0
            cr.set_source_rgba(*c["grid"])
            cr.move_to(pad_l, y)
            cr.line_to(pad_l + plot_w, y)
            cr.stroke()

        # تسميات المحور الرأسي (على اليمين)
        for i in range(0, 5):
            v = y_max * (1 - i / 5.0)
            y = pad_t + plot_h * i / 5.0
            lay = self._layout(cr, fmt_speed(v, self.mode), 8)
            cr.set_source_rgba(*c["text"])
            cr.move_to(pad_l + plot_w + 6, max(0, min(y - 6, H - 14)))
            PangoCairo.show_layout(cr, lay)

        def poly(vals):
            n = len(vals)
            if n < 2:
                return None
            step = plot_w / float(max(self.maxlen - 1, 1))
            start = self.maxlen - n
            pts = []
            for i, v in enumerate(vals):
                x = pad_l + (start + i) * step
                y = pad_t + plot_h * (1 - min(v / y_max, 1.0))
                pts.append((x, y))
            return pts

        base_y = pad_t + plot_h
        for vals, key in ((self.tx, "up"), (self.rx, "down")):
            pts = poly(vals)
            if not pts:
                continue
            col = c[key]
            # تعبئة شفافة تحت الخط
            cr.set_source_rgba(col[0], col[1], col[2], 0.16)
            cr.move_to(pts[0][0], base_y)
            for (x, y) in pts:
                cr.line_to(x, y)
            cr.line_to(pts[-1][0], base_y)
            cr.close_path()
            cr.fill()
            # الخط الرئيسي
            cr.set_source_rgb(col[0], col[1], col[2])
            cr.set_line_width(2.0)
            cr.set_line_join(cairo.LINE_JOIN_ROUND)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.move_to(pts[0][0], pts[0][1])
            for (x, y) in pts[1:]:
                cr.line_to(x, y)
            cr.stroke()

        # القيم الحالية أعلى اليسار
        cur = "↓ %s   ↑ %s" % (
            fmt_speed(self.cur_rx, self.mode),
            fmt_speed(self.cur_tx, self.mode),
        )
        lay = self._layout(cr, cur, 9)
        cr.set_source_rgba(*c["text"])
        cr.move_to(pad_l + 4, 2)
        PangoCairo.show_layout(cr, lay)
        return False
