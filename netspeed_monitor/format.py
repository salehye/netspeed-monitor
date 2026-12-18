# -*- coding: utf-8 -*-
"""تنسيق السرعات والأحجام (KB/s مقابل Kbps) وفق إعدادات المستخدم."""


def fmt_speed(bps, mode="KB/s"):
    """تنسيق سرعة بالبايت/ثانية إلى نص مقروء.

    mode = "KB/s" : مقادير ثنائية (1 KB = 1024 بايت) — KB/s, MB/s, GB/s
    mode = "Kbps" : بتات عشرية كما تعلنها مزودات الخدمة (1 Kbps = 1000 بت)
    """
    try:
        bps = float(bps)
    except (TypeError, ValueError):
        bps = 0.0
    if bps < 0 or bps != bps:  # سالب أو NaN
        bps = 0.0

    if mode == "Kbps":
        value = bps * 8.0
        step = 1000.0
        names = ("bps", "Kbps", "Mbps", "Gbps")
    else:
        value = bps
        step = 1024.0
        names = ("B/s", "KB/s", "MB/s", "GB/s")

    i = 0
    while value >= step and i < len(names) - 1:
        value /= step
        i += 1

    if i == 0:
        return "%d %s" % (int(round(value)), names[i])
    return "%.1f %s" % (value, names[i])


def fmt_bytes(nbytes):
    """تنسيق حجم بالبايت إلى نص مقروء (KB/MB/GB/TB)."""
    try:
        nbytes = float(nbytes)
    except (TypeError, ValueError):
        nbytes = 0.0
    if nbytes < 0 or nbytes != nbytes:
        nbytes = 0.0

    step = 1024.0
    names = ("B", "KB", "MB", "GB", "TB")
    i = 0
    value = nbytes
    while value >= step and i < len(names) - 1:
        value /= step
        i += 1

    if i == 0:
        return "%d B" % int(round(value))
    if i == 1:
        return "%.1f %s" % (value, names[i])
    return "%.2f %s" % (value, names[i])
