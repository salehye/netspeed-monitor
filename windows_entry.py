"""PyInstaller entry point for the Windows Qt application."""

import sys

from netspeed_monitor.qt_app import main


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
