#!/usr/bin/env python3
"""Entry point:  python3 main.py [command] [options]"""
import sys

from osrm.app import main

if __name__ == "__main__":
    sys.exit(main())
