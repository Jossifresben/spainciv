"""District names from OpenStreetMap, matched to INE census districts by shape.

INE numbers its census districts (Madrid "distrito 02") but does not name them.
OpenStreetMap maps city districts as administrative boundaries (admin_level 9)
with names. Two Overpass queries are cached once, with hashes in the manifest:
the names and centres of every level-9 relation in Spain, then the shapes of
those whose centre lies in a municipality with several INE districts. Relations
tagged `ref:ine` are INE population entities (parishes, pedanías), not districts,
so they are left out.

An INE district takes an OSM name only when the two shapes are each other's
best match and their intersection-over-union is at least MIN_IOU. Where the
borders disagree, the district keeps its number. Names are never typed by hand.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
from urllib.parse import urlencode

import geopandas as gpd
import pandas as pd
import shapely
from shapely.geometry import LineString
from shapely.ops import polygonize

from . import fetch as fetch_mod

OSM_ID = "osm_districts"
HOSTS = ("https://overpass-api.de", "https://lz4.overpass-api.de", "https://z.overpass-api.de")
MIN_IOU = 0.6
Q_CENTRES = (
    '[out:json][timeout:220];area["ISO3166-1"="ES"][admin_level=2]->.es;'
    'rel(area.es)["boundary"="administrative"]["admin_level"="9"];out tags center;'
)
Q_SHAPES = "[out:json][timeout:260];rel(id:{ids});out geom;"


def _overpass(query: str, dest: Path) -> None:
    """POST a query to the first Overpass mirror that answers with JSON; write the body to dest."""
    from urllib.request import Request, urlopen

    last: Exception | None = None
    for host in HOSTS:
        req = Request(f"{host}/api/interpreter", data=urlencode({"data": query}).encode(),
                      headers={"User-Agent": "hexpana-pipeline"})
        try:
            with urlopen(req, timeout=300) as resp:
                body = resp.read()
            json.loads(body)  # an HTML error page is not data
        except Exception as e:  # noqa: BLE001 - try the next mirror
            last = e
            continue
        dest.write_bytes(body)
        return
    raise RuntimeError(f"Overpass unavailable on every mirror: {last}")


def candidate_ids(elements: list[dict], muns: gpd.GeoDataFrame) -> list[int]:
    """Level-9 relations (not INE entities) whose centre lies in one of `muns` (EPSG:4326)."""
    els = [e for e in elements if "center" in e and "name" in e.get("tags", {}) and "ref:ine" not in e["tags"]]
    if not els:
        return []
    pts = gpd.GeoDataFrame({"id": [e["id"] for e in els]},
                           geometry=gpd.points_from_xy([e["center"]["lon"] for e in els], [e["center"]["lat"] for e in els]),
                           crs=4326)
    return sorted(gpd.sjoin(pts, muns[["geometry"]], predicate="within").id.unique().tolist())


def fetch_districts(muns: gpd.GeoDataFrame, *, cache: Path | None = None) -> Path | None:
    """Cached Overpass shapes of OSM districts inside `muns` (EPSG:4326). None if Overpass is down and nothing is cached."""
    root = (cache or fetch_mod.cache_dir()) / "raw" / OSM_ID
    root.mkdir(parents=True, exist_ok=True)
    centres, shapes = root / "centres.json", root / "shapes.json"
    try:
        if not centres.exists():
            _overpass(Q_CENTRES, centres)
        if not shapes.exists():
            ids = candidate_ids(json.loads(centres.read_text())["elements"], muns)
            _overpass(Q_SHAPES.format(ids=",".join(map(str, ids))), shapes)
    except RuntimeError as e:
        print(f"warning: {e}; districts keep their numbers")
        return None
    _record(centres, shapes)
    return shapes


def _record(centres: Path, shapes: Path) -> None:
    sha = hashlib.sha256((fetch_mod._sha256(centres) + fetch_mod._sha256(shapes)).encode()).hexdigest()
    entries = fetch_mod._load(fetch_mod.MANIFEST)
    if entries.get(OSM_ID, {}).get("sha256") != sha:
        entries[OSM_ID] = {
            "id": OSM_ID,
            "url": "https://overpass-api.de/api/interpreter (admin_level=9 boundaries in Spain: centres, then shapes)",
            "page": "https://www.openstreetmap.org/copyright",
            "retrieved": dt.date.fromtimestamp(shapes.stat().st_mtime).isoformat(),
            "bytes": centres.stat().st_size + shapes.stat().st_size,
            "sha256": sha,
            "license": "ODbL 1.0, © OpenStreetMap contributors",
            "publisher": "OpenStreetMap",
            "title_es": "Nombres de distritos: límites administrativos de nivel 9 de OpenStreetMap",
            "title_en": "District names: OpenStreetMap level-9 administrative boundaries",
        }
    fetch_mod._save(fetch_mod.MANIFEST, entries)


def osm_polygons(elements: list[dict]) -> gpd.GeoDataFrame:
    """Relation members (ways with geometry) -> polygons: outer rings minus inner rings. EPSG:4326."""
    rows = []
    for e in elements:
        ways = [m for m in e.get("members", []) if m.get("type") == "way" and "geometry" in m]
        line = lambda m: LineString([(p["lon"], p["lat"]) for p in m["geometry"]])  # noqa: E731
        outer = [line(m) for m in ways if m.get("role") in ("outer", "")]
        inner = [line(m) for m in ways if m.get("role") == "inner"]
        poly = shapely.union_all(list(polygonize(outer))) if outer else None
        if poly is None or poly.is_empty:
            continue
        if inner:
            poly = poly.difference(shapely.union_all(list(polygonize(inner))))
        rows.append((e["id"], e.get("tags", {}).get("name"), poly))
    return gpd.GeoDataFrame({"oid": [r[0] for r in rows], "name": [r[1] for r in rows]},
                            geometry=[r[2] for r in rows], crs=4326)


def match_names(districts: gpd.GeoDataFrame, osm: gpd.GeoDataFrame, min_iou: float = MIN_IOU) -> pd.Series:
    """Name per district code ('dist') where an OSM shape is its mutual best match with IoU >= min_iou.

    Both frames must share an equal-area CRS.
    """
    if districts.empty or osm.empty:
        return pd.Series(dtype=object)
    d = districts[["dist", "geometry"]].assign(da=districts.area)
    o = osm[["oid", "name", "geometry"]].assign(oa=osm.area)
    pairs = gpd.overlay(d, o, how="intersection", keep_geom_type=True)
    if pairs.empty:
        return pd.Series(dtype=object)
    inter = pairs.area
    pairs["iou"] = inter / (pairs.da + pairs.oa - inter)
    best_d = pairs.sort_values("iou").groupby("dist").tail(1)
    best_o = pairs.sort_values("iou").groupby("oid").tail(1)
    mutual = best_d.merge(best_o[["dist", "oid"]], on=["dist", "oid"])
    named = mutual[(mutual.iou >= min_iou) & mutual.name.notna()]
    return named.set_index("dist").name.sort_index()
