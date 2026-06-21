from __future__ import annotations

import hashlib
import re


_WS_RE = re.compile(r"\s+")


def normalize_text(text: str) -> str:
    return _WS_RE.sub(" ", text or "").strip()


def content_hash(author_handle: str, text: str, posted_at: str | None) -> str:
    material = "|".join(
        [
            author_handle.strip().lower().lstrip("@"),
            normalize_text(text).lower(),
            posted_at or "",
        ]
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()
