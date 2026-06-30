"""
WardrobeOS entry point.

Run with: python main.py
"""

from __future__ import annotations

import sys

from app.application import run

if __name__ == "__main__":
    sys.exit(run())
