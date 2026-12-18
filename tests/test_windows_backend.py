import sys
from unittest import skipUnless


@skipUnless(sys.platform == "win32", "Windows backend smoke test")
def test_windows_backend_returns_counters_and_connection_shape():
    from netspeed_monitor.windows_backend import (
        connection_summary,
        list_interfaces,
        read_counters,
    )

    counters = read_counters()
    assert isinstance(counters, dict)
    assert all(
        isinstance(name, str)
        and len(values) == 2
        and all(isinstance(value, int) for value in values)
        for name, values in counters.items()
    )

    interfaces = list_interfaces()
    assert isinstance(interfaces, list)
    assert all("loopback" not in name.casefold() for name in interfaces)
    summary = connection_summary(interfaces)
    assert len(summary) == 3
    assert summary[0] in {"wifi", "ethernet", "mobile", "none"}


@skipUnless(sys.platform == "win32", "Windows path smoke test")
def test_windows_user_data_uses_roaming_and_local_appdata(monkeypatch, tmp_path):
    from netspeed_monitor.config import default_config_path
    from netspeed_monitor.stats import default_data_dir

    roaming = tmp_path / "Roaming"
    local = tmp_path / "Local"
    monkeypatch.setenv("APPDATA", str(roaming))
    monkeypatch.setenv("LOCALAPPDATA", str(local))

    assert str(default_config_path()) == str(roaming / "netspeed-monitor" / "config.json")
    assert str(default_data_dir()) == str(local / "netspeed-monitor")
