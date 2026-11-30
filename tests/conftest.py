"""Cho pytest tìm thấy helpers.py và thư mục gốc của game."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import helpers  # noqa: E402,F401
