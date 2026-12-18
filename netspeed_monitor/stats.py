# -*- coding: utf-8 -*-
"""سجل الاستخدام في SQLite: صفوف يومية لكل واجهة + إجماليات + تصدير CSV.

- التصفير التلقائي عند منتصف الليل يتحقق طبيعيًا لأن كل يوم يملك مفتاح تاريخ
  مستقلًا؛ يكفي تجميع الفروقات في صف اليوم الحالي.
- الكتابة للقرص مجمّعة (كل 5 ثوانٍ تقريبًا) لتقليل الإدخال/الإخراج.
"""

import csv
import os
import sqlite3
import time

from .format import fmt_bytes


def default_data_dir():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Local"
        )
        return os.path.join(base, "netspeed-monitor")
    return os.path.join(os.path.expanduser("~"), ".local", "share", "netspeed-monitor")


class Stats(object):
    def __init__(self, db_path=None, flush_every=5):
        if db_path is None:
            base = default_data_dir()
            os.makedirs(base, exist_ok=True)
            db_path = os.path.join(base, "stats.db")
        self.db_path = db_path
        self.flush_every = flush_every
        self._pending = {}          # iface -> [rx, tx]
        self._pending_ticks = 0
        self._conn = sqlite3.connect(db_path)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._init_schema()

    def _init_schema(self):
        with self._conn:
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS daily_iface (
                        date  TEXT NOT NULL,
                        iface TEXT NOT NULL,
                        rx    INTEGER NOT NULL DEFAULT 0,
                        tx    INTEGER NOT NULL DEFAULT 0,
                        PRIMARY KEY (date, iface)
                   )"""
            )
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS meta (
                        key   TEXT PRIMARY KEY,
                        value TEXT
                   )"""
            )

    # ---- التسجيل ----
    def add(self, deltas):
        """أضف فروقات هذا الثانية: {iface: (rx, tx)}."""
        if not deltas:
            return
        for iface, (rx, tx) in deltas.items():
            if rx == 0 and tx == 0:
                continue
            acc = self._pending.setdefault(iface, [0, 0])
            acc[0] += int(rx)
            acc[1] += int(tx)
        self._pending_ticks += 1
        if self._pending_ticks >= self.flush_every:
            self.flush()

    def flush(self):
        """اكتب الفروقات المجمّعة إلى قاعدة البيانات."""
        if not self._pending:
            return
        today = self._today()
        rows = [
            (today, iface, v[0], v[1]) for iface, v in self._pending.items()
        ]
        with self._conn:
            self._conn.executemany(
                """INSERT INTO daily_iface (date, iface, rx, tx) VALUES (?, ?, ?, ?)
                   ON CONFLICT(date, iface) DO UPDATE SET
                       rx = rx + excluded.rx,
                       tx = tx + excluded.tx""",
                rows,
            )
        self._pending.clear()
        self._pending_ticks = 0

    # ---- استعلامات ----
    @staticmethod
    def _today():
        return time.strftime("%Y-%m-%d")

    @staticmethod
    def _month_start():
        return time.strftime("%Y-%m") + "-01"

    def _sum(self, where, args):
        row = self._conn.execute(
            "SELECT COALESCE(SUM(rx),0), COALESCE(SUM(tx),0) "
            "FROM daily_iface " + where,
            args,
        ).fetchone()
        return int(row[0]), int(row[1])

    def today(self):
        """(rx, tx) إجمالي اليوم بالبايت."""
        self.flush()
        return self._sum("WHERE date = ?", (self._today(),))

    def month(self):
        """(rx, tx) إجمالي الشهر الحالي بالبايت."""
        self.flush()
        return self._sum("WHERE date >= ?", (self._month_start(),))

    def last_days(self, n=7):
        """آخر n أيام: [(date, rx, tx)] تنازليًا."""
        self.flush()
        rows = self._conn.execute(
            """SELECT date, SUM(rx), SUM(tx) FROM daily_iface
               GROUP BY date ORDER BY date DESC LIMIT ?""",
            (n,),
        ).fetchall()
        return [(r[0], int(r[1]), int(r[2])) for r in rows]

    # ---- تصفير وصيانة ----
    def reset_today(self):
        self.flush()
        with self._conn:
            self._conn.execute(
                "DELETE FROM daily_iface WHERE date = ?", (self._today(),)
            )

    def reset_month(self):
        self.flush()
        with self._conn:
            self._conn.execute(
                "DELETE FROM daily_iface WHERE date >= ?", (self._month_start(),)
            )

    def cleanup(self, retention_days):
        """احذف السجلات الأقدم من retention_days. يعيد عدد الصفوف المحذوفة."""
        try:
            days = int(retention_days)
        except (TypeError, ValueError):
            days = 365
        cutoff = time.strftime(
            "%Y-%m-%d", time.localtime(time.time() - days * 86400)
        )
        with self._conn:
            cur = self._conn.execute(
                "DELETE FROM daily_iface WHERE date < ?", (cutoff,)
            )
            return cur.rowcount

    # ---- تصدير CSV ----
    def export_csv(self, path):
        """صدّر الإجماليات اليومية (كل التاريخ) إلى CSV متوافق مع Excel."""
        self.flush()
        rows = self._conn.execute(
            """SELECT date, SUM(rx), SUM(tx) FROM daily_iface
               GROUP BY date ORDER BY date"""
        ).fetchall()
        with open(path, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh)
            w.writerow(["التاريخ", "تنزيل (بايت)", "رفع (بايت)", "تنزيل", "رفع", "الإجمالي"])
            for date, rx, tx in rows:
                rx = int(rx)
                tx = int(tx)
                w.writerow(
                    [date, rx, tx, fmt_bytes(rx), fmt_bytes(tx), fmt_bytes(rx + tx)]
                )
        return len(rows)

    # ---- أعلام التنبيهات (meta) ----
    def get_meta(self, key):
        row = self._conn.execute(
            "SELECT value FROM meta WHERE key = ?", (key,)
        ).fetchone()
        return row[0] if row else None

    def set_meta(self, key, value):
        with self._conn:
            self._conn.execute(
                """INSERT INTO meta (key, value) VALUES (?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value""",
                (key, str(value)),
            )

    def close(self):
        try:
            self.flush()
            self._conn.close()
        except sqlite3.Error:
            pass
