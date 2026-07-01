from __future__ import annotations

import re


_non_alnum = re.compile(r"[^a-z0-9]+")
_multi_dash = re.compile(r"-{2,}")


def slugify(text: str, *, max_len: int = 60) -> str:
    s = (text or "").strip().lower()
    s = _non_alnum.sub("-", s)
    s = _multi_dash.sub("-", s).strip("-")
    if not s:
        return "untitled"
    return s[:max_len].strip("-")

