# -*- coding: utf-8 -*-
"""إعدادات التطبيق — ملف JSON في ~/.config/netspeed-monitor/config.json"""

import json
import os
import tempfile


DEFAULTS = {
    "unit_mode": "KB/s",        # "KB/s" أو "Kbps"
    "interval": 1.0,            # فترة القراءة بالثواني من /proc/net/dev
    "interfaces": [],           # قائمة فارغة = تلقائي (كل الواجهات الفيزيائية)
    "theme": "dark",            # "dark" أو "light"
    "show_widget": True,        # إظهار العنصر العائم
    "keep_above": True,         # البقاء فوق النوافذ
    "autohide": True,           # خفوت تلقائي بعد 5 ثوانٍ سكون
    "widget_x": -1,             # موضع العنصر العائم (-1 = الافتراضي)
    "widget_y": -1,
    "show_dashboard_at_start": True,
    "cap_gb": 0.0,              # حد شهري بالغيغابايت (0 = معطل)
    "retention_days": 365,      # مدة الاحتفاظ بالسجلات
}


def default_config_path():
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Roaming"
        )
        return os.path.join(base, "netspeed-monitor", "config.json")
    return os.path.join(
        os.path.expanduser("~"), ".config", "netspeed-monitor", "config.json"
    )


class Config(object):
    def __init__(self, path=None):
        self.path = path or default_config_path()
        self._data = dict(DEFAULTS)
        self.load()

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                stored = json.load(fh)
            if isinstance(stored, dict):
                merged = dict(DEFAULTS)
                for k, v in stored.items():
                    if k in merged:
                        merged[k] = v
                self._data = merged
        except (OSError, ValueError):
            pass

    def save(self):
        d = os.path.dirname(self.path)
        if d:
            os.makedirs(d, exist_ok=True)
        # كتابة ذرّية: ملف مؤقت ثم استبدال
        try:
            fd, tmp = tempfile.mkstemp(dir=d, prefix=".config-", suffix=".json")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self._data, fh, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
        except OSError:
            pass

    def get(self, key, default=None):
        return self._data.get(key, DEFAULTS.get(key, default))

    def set(self, key, value, save=True):
        self._data[key] = value
        if save:
            self.save()
