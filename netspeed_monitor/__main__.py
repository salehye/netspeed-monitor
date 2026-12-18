# -*- coding: utf-8 -*-
"""نقطة الدخول: python3 -m netspeed_monitor"""

import sys

if __name__ == "__main__":
    if sys.platform == "win32":
        from .qt_app import main
    else:
        from .app import main

    sys.exit(main(sys.argv[1:]))
