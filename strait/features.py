"""這一份程式附了哪些選用功能。

公開版不附 warnings.py：日本海保的 robots.txt 不允許自動抓取那些頁面。
"""
from importlib.util import find_spec

WARNINGS = find_spec("strait.warnings") is not None
