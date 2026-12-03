from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path


class StemCache:
    def __init__(self, root: str | None = None):
        base = root or os.path.join(str(Path.home()), ".angelus_studio_cache")
        self.root = base
        os.makedirs(self.root, exist_ok=True)

    def key_for_file(self, file_path: str) -> str:
        stat = os.stat(file_path)
        raw = f"{os.path.abspath(file_path)}|{stat.st_mtime_ns}|{stat.st_size}"
        return hashlib.sha1(raw.encode("utf-8")).hexdigest()

    def dir_for_key(self, cache_key: str) -> str:
        path = os.path.join(self.root, cache_key)
        os.makedirs(path, exist_ok=True)
        return path

    def debug_path(self, cache_key: str) -> str:
        return os.path.join(self.dir_for_key(cache_key), "debug.json")

    def store_debug(self, cache_key: str, debug: dict) -> None:
        with open(self.debug_path(cache_key), "w", encoding="utf-8") as f:
            json.dump(debug, f, indent=2, ensure_ascii=False)

    def load_debug(self, cache_key: str) -> dict | None:
        path = self.debug_path(cache_key)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
