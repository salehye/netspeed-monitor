# -*- coding: utf-8 -*-
"""كشف واجهات الشبكة وتصنيفها (واي فاي/إيثرنت/جوال) وقراءة SSID و IP."""

import json
import os
import socket
import subprocess
import time

SYS_CLASS_NET = "/sys/class/net"

# بادئات الواجهات الافتراضية/الخاصة بالحاويات التي نتجاهلها
VIRTUAL_PREFIXES = (
    "lo", "veth", "br-", "docker", "virbr", "tun", "tap", "wg", "zt",
    "vboxnet", "vmnet", "lxcbr", "podman", "cni", "flannel", "tailscale",
    "utun", "awdl", "llw", "bridge", "dummy",
)

_TYPE_AR = {
    "wifi": "واي فاي",
    "ethernet": "إيثرنت",
    "mobile": "بيانات الجوال",
}

_ssid_cache = {}          # iface -> (monotonic, ssid|None)
_wireless_cache = [0.0, set()]


def _type_ar(t):
    return _TYPE_AR.get(t, t)


def _proc_wireless_names():
    """أسماء الواجهات اللاسلكية من /proc/net/wireless (مع كاش 5 ثوانٍ)."""
    now = time.monotonic()
    if now - _wireless_cache[0] < 5.0:
        return _wireless_cache[1]
    names = set()
    try:
        with open("/proc/net/wireless", "r") as fh:
            for line in fh.readlines()[2:]:
                name = line.split(":", 1)[0].strip()
                if name:
                    names.add(name)
    except OSError:
        pass
    _wireless_cache[0] = now
    _wireless_cache[1] = names
    return names


def list_physical():
    """قائمة الواجهات الفيزيائية المتصلة فعليًا (باستبعاد lo والافتراضية)."""
    try:
        names = sorted(os.listdir(SYS_CLASS_NET))
    except OSError:
        return []
    out = []
    for n in names:
        if n == "lo" or n.startswith(VIRTUAL_PREFIXES):
            continue
        # الواجهات الفيزيائية لها مجلد device (PCI/USB)
        if not os.path.isdir(os.path.join(SYS_CLASS_NET, n, "device")):
            continue
        out.append(n)
    return out


def iface_type(name):
    """نوع الواجهة: wifi أو ethernet أو mobile."""
    if name.startswith(("wwan", "rmnet", "ppp", "usb")):
        return "mobile"
    if (
        os.path.isdir(os.path.join(SYS_CLASS_NET, name, "wireless"))
        or os.path.isdir(os.path.join(SYS_CLASS_NET, name, "phy80211"))
        or name in _proc_wireless_names()
    ):
        return "wifi"
    return "ethernet"


def get_ssid(name, max_age=5.0):
    """قراءة SSID للشبكة الحالية عبر iwgetid ثم nmcli (مع كاش 5 ثوانٍ)."""
    now = time.monotonic()
    cached = _ssid_cache.get(name)
    if cached and now - cached[0] < max_age:
        return cached[1]

    ssid = None
    try:
        r = subprocess.run(
            ["iwgetid", name, "-r"],
            capture_output=True, text=True, timeout=2,
        )
        if r.returncode == 0 and r.stdout.strip():
            ssid = r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass

    if not ssid:
        try:
            r = subprocess.run(
                ["nmcli", "-t", "-f", "GENERAL.CONNECTION", "device", "show", name],
                capture_output=True, text=True, timeout=2,
            )
            if r.returncode == 0:
                for line in r.stdout.splitlines():
                    if line.startswith("GENERAL.CONNECTION:"):
                        val = line.split(":", 1)[1].strip()
                        if val and val != "--":
                            ssid = val
                        break
        except (OSError, subprocess.SubprocessError):
            pass

    _ssid_cache[name] = (now, ssid)
    return ssid


def get_ip(name):
    """عنوان IPv4 للواجهة عبر ip -j ثم حيلة socket كبديل."""
    try:
        r = subprocess.run(
            ["ip", "-j", "-4", "addr", "show", "dev", name],
            capture_output=True, text=True, timeout=2,
        )
        if r.returncode == 0 and r.stdout.strip():
            data = json.loads(r.stdout)
            for d in data:
                for a in d.get("addr_info", []):
                    local = a.get("local")
                    if local:
                        return local
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.settimeout(0.5)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return ""


def default_route_iface():
    """الواجهة التي تحمل المسار الافتراضي من /proc/net/route."""
    try:
        with open("/proc/net/route", "r") as fh:
            for line in fh.readlines()[1:]:
                f = line.split()
                if len(f) > 1 and f[1] == "00000000":
                    return f[0]
    except OSError:
        pass
    return None


def connection_summary(selected=None):
    """ملخص الاتصال الحالي.

    يعيد (type, title, detail) حيث:
      type  : wifi | ethernet | mobile | none
      title : اسم الشبكة (SSID) أو اسم الواجهة
      detail: سطر وصفي فرعي (النوع · الواجهة · IP)
    """
    ifaces = list(selected) if selected else list_physical()
    if not ifaces:
        return ("none", "غير متصل", "")

    primary = default_route_iface()
    if primary not in ifaces:
        primary = ifaces[0]

    t = iface_type(primary)
    ip = get_ip(primary)
    if t == "wifi":
        ssid = get_ssid(primary) or primary
        detail = "%s · %s · %s" % (_type_ar(t), primary, ip) if ip else \
                 "%s · %s" % (_type_ar(t), primary)
        return (t, ssid, detail)
    if t == "mobile":
        return (t, "الاتصال الخلوي", "%s · %s" % (primary, ip))
    detail = "%s · %s" % (_type_ar(t), ip) if ip else _type_ar(t)
    return (t, primary, detail)
