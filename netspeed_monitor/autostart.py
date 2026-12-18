# -*- coding: utf-8 -*-
"""إدارة الإقلاع التلقائي ومدخل قائمة التطبيقات (ملفات .desktop)."""

import os

AUTOSTART_DIR = os.path.join(os.path.expanduser("~"), ".config", "autostart")
APPLICATIONS_DIR = os.path.join(os.path.expanduser("~"), ".local", "share", "applications")
BIN_PATH = os.path.join(os.path.expanduser("~"), ".local", "bin", "netmon")

_TEMPLATE = """[Desktop Entry]
Type=Application
Name=مراقب سرعة الشبكة
Comment=مراقبة سرعة الإنترنت واستخدام البيانات اليومي والشهري
Exec={exec_line}
Icon={icon}
Terminal=false
Categories=Network;Monitor;Utility;
StartupNotify=false
X-GNOME-Autostart-enabled=true
"""


def _project_root():
    # netspeed_monitor/ -> المجلد الأب هو جذر المشروع
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def launcher_path():
    """مسار المشغّل المثبت، أو مشغّل مجلد المصدر إن لم يوجد تثبيت."""
    if os.path.exists(BIN_PATH):
        return BIN_PATH
    cand = os.path.join(_project_root(), "netmon")
    return cand if os.path.exists(cand) else "netmon"


def icon_ref():
    """اسم الأيقونة إن كان التثبيت في hicolor، وإلا مسار SVG الكامل."""
    if os.path.exists(BIN_PATH):
        return "netspeed-monitor"
    cand = os.path.join(_project_root(), "data", "icons", "netspeed-monitor.svg")
    return cand if os.path.exists(cand) else "netspeed-monitor"


def autostart_file():
    return os.path.join(AUTOSTART_DIR, "netspeed-monitor.desktop")


def is_enabled():
    return os.path.exists(autostart_file())


def _write(path, background):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if background:
        exec_line = '"%s" --background' % launcher_path()
    else:
        exec_line = '"%s"' % launcher_path()
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(_TEMPLATE.format(exec_line=exec_line, icon=icon_ref()))


def enable(background=True):
    """فعّل التشغيل عند إقلاع النظام (~/.config/autostart)."""
    _write(autostart_file(), background)


def disable():
    try:
        os.remove(autostart_file())
    except OSError:
        pass


def install_app_entry():
    """ثبّت مدخل قائمة التطبيقات (~/.local/share/applications)."""
    _write(os.path.join(APPLICATIONS_DIR, "netspeed-monitor.desktop"), False)
