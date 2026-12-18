# -*- coding: utf-8 -*-
"""مراقبة الشبكة: قراءة /proc/net/dev كل ثانية وحساب سرعات التنزيل/الرفع.

ملاحظة تصميمية: قراءة /proc/net/dev عملية استدعاء نظام رخيصة جدًا (أجزاء من
الميلي ثانية)، لذلك نستخدم مؤقّت GLib في الخيط الرئيسي بدل خيط منفصل — هذا
يوفّر أقل استهلاك CPU/RAM وبلا أقفال أو تعقيد تعدد الخيوط.
"""

import time
import sys
from collections import deque

if sys.platform == "win32":
    from .windows_backend import list_interfaces as list_physical
else:
    from .netinfo import list_physical

PROC_NET_DEV = "/proc/net/dev"


class NetMonitor(object):
    @staticmethod
    def _resolve_interfaces(interfaces):
        """إذا كانت القائمة فارغة، استخدم الاكتشاف التلقائي للواجهات الفيزيائية."""
        if interfaces is None:
            return list_physical()
        selected = list(interfaces or [])
        return selected if selected else list_physical()

    def __init__(self, interfaces=None, maxlen=180):
        self.interfaces = self._resolve_interfaces(interfaces)
        self.rx_bps = 0.0            # بايت/ثانية (تنزيل)
        self.tx_bps = 0.0            # بايت/ثانية (رفع)
        self.deltas = {}             # آخر فروقات لكل واجهة: {iface: (rx, tx)}
        self.paused = False
        self.ticks = 0
        self.buffer = deque(maxlen=maxlen)   # تاريخ (rx_bps, tx_bps) للرسم البياني
        self._last = {}
        self._last_t = time.monotonic()
        self._prime()

    # ---- القراءة من النواة ----
    @staticmethod
    def _read_counters():
        """{iface: (rx_bytes, tx_bytes)} من مزود عدادات النظام."""
        if sys.platform == "win32":
            from .windows_backend import read_counters

            return read_counters()
        counters = {}
        try:
            with open(PROC_NET_DEV, "r") as fh:
                lines = fh.readlines()[2:]      # تجاهل سطري الترويسة
        except OSError:
            return counters
        for line in lines:
            if ":" not in line:
                continue
            iface, rest = line.split(":", 1)
            fields = rest.split()
            if len(fields) < 9:
                continue
            try:
                counters[iface.strip()] = (int(fields[0]), int(fields[8]))
            except ValueError:
                continue
        return counters

    def _prime(self):
        """خذ لقطة أولية دون احتساب فروقات سابقة."""
        self._last = self._read_counters()
        self._last_t = time.monotonic()

    def set_interfaces(self, interfaces):
        self.interfaces = self._resolve_interfaces(interfaces)
        self._prime()          # كي لا نحسب فرقًا ضخمًا عند تبديل التحديد

    # ---- نبضة كل فترة ----
    def tick(self):
        """اقرأ العدّادات واحسب السرعات الحالية. يُستدعى كل ثانية."""
        now = time.monotonic()
        dt = max(now - self._last_t, 1e-6)
        cur = self._read_counters()

        deltas = {}
        rx_total = 0
        tx_total = 0
        for iface in self.interfaces:
            if iface not in cur:
                continue
            prev = self._last.get(iface)
            if prev is None:
                continue        # واجهة جديدة: نبدأ من الآن دون احتساب التاريخ
            drx = cur[iface][0] - prev[0]
            dtx = cur[iface][1] - prev[1]
            if drx < 0:
                drx = 0         # إعادة ضبط العدّاد (إعادة تحميل وحدة مثلًا)
            if dtx < 0:
                dtx = 0
            if drx or dtx:
                deltas[iface] = (drx, dtx)
            rx_total += drx
            tx_total += dtx

        self._last = cur
        self._last_t = now
        self.deltas = deltas

        if self.paused:
            self.rx_bps = 0.0
            self.tx_bps = 0.0
        else:
            self.rx_bps = rx_total / dt
            self.tx_bps = tx_total / dt

        self.buffer.append((self.rx_bps, self.tx_bps))
        self.ticks += 1
