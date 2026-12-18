# -*- coding: utf-8 -*-
"""نقطة الدخول: python3 -m netspeed_monitor"""

import sys

from .app import main

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
