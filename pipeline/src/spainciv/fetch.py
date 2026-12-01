"""Download a registered source into the cache and record its provenance.

Each call writes (or confirms) a manifest entry: url, retrieval date, bytes,
sha256, licence and publisher. A file already in the cache is adopted, not
downloaded again; its retrieval date is the file's modification date.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
from pathlib import Path
from urllib.request import Request, urlopen

from .sources import SOURCES

MANIFEST = Path(__file__).resolve().parents[2] / "manifest.json"


def cache_dir() -> Path:
    return Path(os.environ.get("SPAINCIV_CACHE", Path.home() / ".cache" / "spainciv"))


def _default_opener(url: str, timeout: float | None = None):
    return urlopen(Request(url, headers={"User-Agent": "hexpana-pipeline"}), timeout=timeout)


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load(manifest: Path) -> dict[str, dict]:
    if not manifest.exists():
        return {}
    return {e["id"]: e for e in json.loads(manifest.read_text())}


def _save(manifest: Path, entries: dict[str, dict]) -> None:
    text = json.dumps([entries[k] for k in sorted(entries)], indent=2, ensure_ascii=False) + "\n"
    if not manifest.exists() or manifest.read_text() != text:
        manifest.write_text(text)


def fetch(source_id: str, *, cache: Path | None = None, manifest: Path = MANIFEST, opener=_default_opener) -> Path:
    if source_id not in SOURCES:
        raise KeyError(f"unknown source id: {source_id!r}")
    src = SOURCES[source_id]
    dest = (cache or cache_dir()) / "raw" / src.id / src.filename
    if not dest.exists() and src.manual:
        raise FileNotFoundError(f"{src.id}: the publisher blocks scripted downloads. Download {src.url} "
                                f"in a browser (from {src.page}) and put it at {dest}")
    if not dest.exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        with opener(src.url, timeout=600) as resp, open(tmp, "wb") as out:
            shutil.copyfileobj(resp, out, 1 << 20)
        tmp.rename(dest)
    sha = _sha256(dest)
    entries = _load(manifest)
    old = entries.get(src.id)
    if not old or old["sha256"] != sha or old["url"] != src.url:
        entries[src.id] = {
            "id": src.id,
            "url": src.url,
            "page": src.page,
            "retrieved": dt.date.fromtimestamp(dest.stat().st_mtime).isoformat(),
            "bytes": dest.stat().st_size,
            "sha256": sha,
            "license": src.license,
            "publisher": src.publisher,
            "title_es": src.title_es,
            "title_en": src.title_en,
        }
    _save(manifest, entries)
    return dest
