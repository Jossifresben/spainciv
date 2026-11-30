import hashlib
import io
import json

import pytest

from spainciv import fetch as fetch_mod
from spainciv.sources import SOURCES, Source

PAYLOAD = b"Municipios;Sexo;Periodo;Total\n28079 Madrid;Total;2025;3.506.730\n"


class FakeOpener:
    def __init__(self):
        self.calls = 0

    def __call__(self, url, timeout=None):
        self.calls += 1
        return io.BytesIO(PAYLOAD)


@pytest.fixture
def source(monkeypatch):
    s = Source(
        id="test_src", url="https://example.org/t.csv", filename="t.csv", page="https://example.org",
        publisher="Test", license="CC0", title_es="Prueba", title_en="Test",
    )
    monkeypatch.setitem(SOURCES, s.id, s)
    return s


def test_fetch_records_manifest_entry(tmp_path, source):
    opener = FakeOpener()
    manifest = tmp_path / "manifest.json"
    path = fetch_mod.fetch(source.id, cache=tmp_path / "cache", manifest=manifest, opener=opener)
    assert path.read_bytes() == PAYLOAD
    entry = json.loads(manifest.read_text())[0]
    assert entry["id"] == "test_src"
    assert entry["url"] == source.url
    assert entry["bytes"] == len(PAYLOAD)
    assert entry["sha256"] == hashlib.sha256(PAYLOAD).hexdigest()
    assert len(entry["retrieved"]) == 10  # YYYY-MM-DD


def test_fetch_is_idempotent(tmp_path, source):
    opener = FakeOpener()
    manifest = tmp_path / "manifest.json"
    p1 = fetch_mod.fetch(source.id, cache=tmp_path / "cache", manifest=manifest, opener=opener)
    before = manifest.read_bytes()
    p2 = fetch_mod.fetch(source.id, cache=tmp_path / "cache", manifest=manifest, opener=opener)
    assert p1 == p2
    assert opener.calls == 1
    assert manifest.read_bytes() == before


def test_fetch_unknown_id_raises(tmp_path):
    with pytest.raises(KeyError, match="nope"):
        fetch_mod.fetch("nope", cache=tmp_path, manifest=tmp_path / "m.json", opener=FakeOpener())
