"""Activity log: every important user action is written as one line in a text file.

2026-12-12 10:22:01 | INFO | client@gymshop.test (#2) | 127.0.0.1 | ORDER_PLACED | {"order_id": 3}
"""

import json
from datetime import datetime
from pathlib import Path

INFO = "INFO"
WARNING = "WARNING"
ERROR = "ERROR"
LEVELS = (INFO, WARNING, ERROR)

SEPARATOR = " | "
COLUMNS = ("date", "level", "user", "ip", "action", "details")


class ActivityLogger:
    def __init__(self, file_path):
        self.file_path = Path(file_path)

    def log(self, action, user="guest", ip="-", details=None, level=INFO):
        line = SEPARATOR.join(
            [
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                level.upper(),
                self._clean(user),
                self._clean(ip),
                self._clean(action).upper(),
                json.dumps(details or {}, ensure_ascii=False, default=str),
            ]
        )
        self.file_path.parent.mkdir(parents=True, exist_ok=True)
        with self.file_path.open("a", encoding="utf-8") as log_file:
            log_file.write(line + "\n")

    def read_entries(self, limit=200, level="", search=""):
        """Return the newest entries first, optionally filtered by level and text."""
        if not self.file_path.exists():
            return []

        lines = self.file_path.read_text(encoding="utf-8").splitlines()
        entries = []
        for line in reversed(lines):
            parts = line.split(SEPARATOR, len(COLUMNS) - 1)
            if len(parts) != len(COLUMNS):
                continue
            entry = dict(zip(COLUMNS, parts, strict=True))
            if level and entry["level"] != level.upper():
                continue
            if search and search.lower() not in line.lower():
                continue
            entries.append(entry)
            if len(entries) >= limit:
                break
        return entries

    @staticmethod
    def _clean(value):
        """Remove new lines and separators so nobody can write fake log lines."""
        return str(value).replace("\r", " ").replace("\n", " ").replace("|", "/")
