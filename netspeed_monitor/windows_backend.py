# -*- coding: utf-8 -*-
"""Windows network counters and connection details (psutil + native tools)."""

import socket
import subprocess
import time
from functools import lru_cache

import psutil

_ssid_cache = {}


@lru_cache(maxsize=1)
def _physical_adapter_names():
    """Ask Windows for physical adapter aliases; return None if unavailable."""
    command = (
        "Get-NetAdapter -Physical | "
        "Select-Object -ExpandProperty Name"
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    names = {line.strip() for line in result.stdout.splitlines() if line.strip()}
    return names if result.returncode == 0 and names else None


def list_interfaces():
    """Return active, non-loopback Windows network adapters."""
    statuses = psutil.net_if_stats()
    addresses = psutil.net_if_addrs()
    physical = _physical_adapter_names()
    physical_casefold = {name.casefold() for name in physical} if physical else None
    result = []
    for name in sorted(statuses):
        status = statuses[name]
        if not status.isup or "loopback" in name.casefold():
            continue
        if physical_casefold is not None and name.casefold() not in physical_casefold:
            continue
        entries = addresses.get(name, ())
        if not any(
            address.family in (socket.AF_INET, socket.AF_INET6)
            and not address.address.startswith("127.")
            and address.address != "::1"
            for address in entries
        ):
            continue
        result.append(name)
    return result


def read_counters():
    """Return {adapter: (received_bytes, sent_bytes)} for all adapters."""
    counters = psutil.net_io_counters(pernic=True) or {}
    return {
        name: (int(counter.bytes_recv), int(counter.bytes_sent))
        for name, counter in counters.items()
    }


def _default_local_ip():
    probes = (
        (socket.AF_INET, ("192.0.2.1", 9)),
        (socket.AF_INET6, ("2001:db8::1", 9, 0, 0)),
    )
    for family, target in probes:
        sock = socket.socket(family, socket.SOCK_DGRAM)
        try:
            sock.connect(target)
            return sock.getsockname()[0].split("%", 1)[0]
        except OSError:
            continue
        finally:
            sock.close()
    return ""


def get_ip(name):
    ips = _interface_ips(name)
    return ips[0] if ips else ""


def _interface_ips(name):
    ips = []
    for address in psutil.net_if_addrs().get(name, ()):
        ip = address.address.split("%", 1)[0]
        if address.family == socket.AF_INET and not ip.startswith("127."):
            ips.append(ip)
        elif address.family == socket.AF_INET6 and ip != "::1":
            ips.append(ip)
    return ips


def get_ssid(name):
    """Read the connected Wi-Fi SSID using Windows' built-in netsh command."""
    cached = _ssid_cache.get(name)
    now = time.monotonic()
    if cached and now - cached[0] < 30:
        return cached[1]
    escaped_name = name.replace("'", "''")
    command = (
        "Get-NetConnectionProfile -InterfaceAlias '%s' | "
        "Select-Object -ExpandProperty Name" % escaped_name
    )
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        profile_name = result.stdout.strip()
        if result.returncode == 0 and profile_name:
            _ssid_cache[name] = (now, profile_name)
            return profile_name
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        _ssid_cache[name] = (now, None)
        return None

    current_name = None
    for line in result.stdout.splitlines():
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        normalized = key.casefold()
        if normalized in ("name", "اسم"):
            current_name = value
        elif normalized == "ssid" and current_name == name:
            if value and value.casefold() != name.casefold():
                _ssid_cache[name] = (now, value)
                return value
    _ssid_cache[name] = (now, None)
    return None


def connection_summary(selected=None):
    """Return (type, display name, details), matching the Linux backend shape."""
    interfaces = list(selected) if selected else list_interfaces()
    if not interfaces:
        return ("none", "غير متصل", "")

    default_ip = _default_local_ip()
    primary = next(
        (name for name in interfaces if default_ip in _interface_ips(name)),
        interfaces[0],
    )
    lowered = primary.casefold()
    if "wi-fi" in lowered or "wifi" in lowered or "wireless" in lowered:
        kind = "wifi"
        title = get_ssid(primary) or primary
        type_label = "واي فاي"
    elif any(token in lowered for token in ("cellular", "mobile", "wwan")):
        kind = "mobile"
        title = "الاتصال الخلوي"
        type_label = "بيانات الجوال"
    else:
        kind = "ethernet"
        title = primary
        type_label = "إيثرنت"

    ip = default_ip if default_ip in _interface_ips(primary) else get_ip(primary)
    details = "%s · %s" % (type_label, primary)
    if ip:
        details += " · %s" % ip
    return (kind, title, details)
