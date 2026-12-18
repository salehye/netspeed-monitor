from unittest.mock import patch

from netspeed_monitor.monitor import NetMonitor


@patch("netspeed_monitor.monitor.list_physical", return_value=["eth0", "wlan0"])
@patch("netspeed_monitor.monitor.NetMonitor._read_counters", return_value={"eth0": (10, 20), "wlan0": (30, 40)})
def test_empty_interfaces_uses_auto_detected_physical_interfaces(mock_read_counters, mock_list_physical):
    mon = NetMonitor([])

    assert mon.interfaces == ["eth0", "wlan0"]
    assert mon._last == {"eth0": (10, 20), "wlan0": (30, 40)}
