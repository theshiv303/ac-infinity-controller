#!/usr/bin/env python3
"""
AC Infinity Controller - Windows GUI Application

A modern Windows application for controlling AC Infinity devices.
Supports both Wi-Fi (AI Controllers) and Bluetooth (Controller 69 Pro) connections.

Usage:
    python main.py

Requirements:
    - Python 3.10+
    - See requirements.txt for dependencies
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.gui.app import main

if __name__ == "__main__":
    main()

