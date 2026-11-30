"""Terrain lenses from the Copernicus DEM GLO-90: mean elevation and mean slope per place.

The DEM comes as 1x1 degree Cloud-Optimized GeoTIFF tiles (3 arc-second, ~90 m)
on AWS open data. Each tile is downloaded once into the cache; its size and
SHA-256 go to `dem_tiles.json`, and the manifest gets one entry for the whole
set (its hash is the SHA-256 of the sorted per-tile lines).

Statistics are computed straight from the pixels inside each place's land (the
municipalities' union), never via census sections: rural sections can be larger
than a hexagon, and spreading them would smear the relief. Pixels are weighted
by cos(latitude), their true area in geographic coordinates, so every value is
an area-weighted mean: additive terms sum(w*x) / sum(w), like every other lens.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import shutil
from collections.abc import Iterable
from pathlib import Path
from urllib.error import HTTPError

import geopandas as gpd
import numpy as np
import pandas as pd

from . import fetch as fetch_mod

DEM_ID = "copernicus_dem_glo90"
BUCKET = "https://copernicus-dem-90m.s3.amazonaws.com"
TILES_FILE = Path(__file__).resolve().parents[2] / "dem_tiles.json"
DEM_LICENSE = (
    "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS "
    "by the European Union and ESA; free use under the Copernicus DEM licence"
)
DEM_PAGE = "https://registry.opendata.aws/copernicus-dem/"
ARCSEC_M = 30.87  # metres per arc-second of latitude
METRIC = ("elevation", "slope")


def tile_name(lat: int, lon: int) -> str:
    """Name of the tile whose south-west corner is (lat, lon)."""
    ns = "N" if lat >= 0 else "S"
    ew = "E" if lon >= 0 else "W"
    return f"Copernicus_DSM_COG_30_{ns}{abs(lat):02d}_00_{ew}{abs(lon):03d}_00_DEM"


def tile_names(boxes: Iterable[tuple[float, float, float, float]]) -> list[str]:
    """Every 1x1 degree tile touched by any (minx, miny, maxx, maxy) box, in lon/lat."""
    cells = set()
    for minx, miny, maxx, maxy in boxes:
        for lat in range(math.floor(miny), math.floor(maxy) + 1):
            for lon in range(math.floor(minx), math.floor(maxx) + 1):
                cells.add((lat, lon))
    return sorted(tile_name(lat, lon) for lat, lon in cells)


def fetch_tiles(names: list[str], *, cache: Path | None = None, opener=fetch_mod._default_opener) -> list[Path]:
    """Download missing tiles (ocean tiles do not exist: 404 is skipped) and record provenance."""
    root = (cache or fetch_mod.cache_dir()) / "raw" / DEM_ID
    root.mkdir(parents=True, exist_ok=True)
    absent_file = root / "absent.json"
    absent = set(json.loads(absent_file.read_text())) if absent_file.exists() else set()
    paths = []
    for name in names:
        dest = root / f"{name}.tif"
        if not dest.exists() and name not in absent:
            tmp = dest.with_suffix(".tif.part")
            try:
                with opener(f"{BUCKET}/{name}/{name}.tif", timeout=600) as resp, open(tmp, "wb") as out:
                    shutil.copyfileobj(resp, out, 1 << 20)
                tmp.rename(dest)
            except HTTPError as e:
                if e.code not in (403, 404):
                    raise
                absent.add(name)
        if dest.exists():
            paths.append(dest)
    absent_file.write_text(json.dumps(sorted(absent)))
    _record(paths)
    return paths


def _record(paths: list[Path]) -> None:
    rows = []
    for p in sorted(paths):
        rows.append({"tile": p.stem, "bytes": p.stat().st_size, "sha256": fetch_mod._sha256(p)})
    TILES_FILE.write_text(json.dumps(rows, indent=1) + "\n")
    tree = hashlib.sha256("".join(f"{r['tile']} {r['sha256']}\n" for r in rows).encode()).hexdigest()
    entries = fetch_mod._load(fetch_mod.MANIFEST)
    old = entries.get(DEM_ID)
    if not old or old["sha256"] != tree:
        entries[DEM_ID] = {
            "id": DEM_ID,
            "url": f"{BUCKET}/ ({len(rows)} tiles, listed in pipeline/dem_tiles.json)",
            "page": DEM_PAGE,
            "retrieved": max(dt.date.fromtimestamp(p.stat().st_mtime) for p in paths).isoformat(),
            "bytes": sum(r["bytes"] for r in rows),
            "sha256": tree,
            "license": DEM_LICENSE,
            "publisher": "Copernicus",
            "title_es": "Modelo digital de elevaciones Copernicus GLO-90 (90 m)",
            "title_en": "Copernicus DEM GLO-90 digital elevation model (90 m)",
        }
    fetch_mod._save(fetch_mod.MANIFEST, entries)


def slope_pct(elev: np.ndarray, lat_rows: np.ndarray, res_deg: float) -> np.ndarray:
    """Slope in percent (rise/run x 100) from a lat/lon grid; rows run north to south."""
    dy = res_deg * 3600 * ARCSEC_M
    dx = dy * np.cos(np.radians(lat_rows))[:, None]
    gy, gx = np.gradient(elev.astype(np.float64))
    return 100.0 * np.hypot(gx / dx, gy / dy)


def zonal_terms(zone_sets: dict[str, gpd.GeoDataFrame], land: gpd.GeoDataFrame, tiles: list[Path]) -> dict[str, pd.DataFrame]:
    """Area-weighted terrain terms per zone: {set: DataFrame[key, lens, num, den]} plus 'ES' totals.

    zone_sets: GeoDataFrames in EPSG:4326 with a 'key' column; zones within a set must not overlap.
    land: polygons (EPSG:4326) that define land; only pixels inside them count.
    """
    import rasterio
    from rasterio.features import rasterize
    from rasterio.windows import from_bounds

    acc = {k: {m: [np.zeros(len(z)), np.zeros(len(z))] for m in METRIC} for k, z in zone_sets.items()}
    total = {m: [0.0, 0.0] for m in METRIC}
    for path in tiles:
        with rasterio.open(path) as src:
            elev = src.read(1, masked=True).filled(np.nan).astype(np.float64)
            t = src.transform
            h, w = elev.shape
            lat_rows = t.f + t.e * (np.arange(h) + 0.5)
            bounds = src.bounds
        weight = np.broadcast_to(np.cos(np.radians(lat_rows))[:, None], (h, w))
        slope = slope_pct(np.nan_to_num(elev, nan=0.0), lat_rows, abs(t.e))
        values = {"elevation": elev, "slope": slope}
        near = land.iloc[land.sindex.query(_box(bounds), predicate="intersects")]
        if near.empty:
            continue
        is_land = rasterize(((g, 1) for g in near.geometry), out_shape=(h, w), transform=t, fill=0, dtype="uint8").astype(bool)
        is_land &= ~np.isnan(elev)
        for m in METRIC:
            total[m][0] += float((weight * values[m])[is_land].sum())
            total[m][1] += float(weight[is_land].sum())
        for k, zones in zone_sets.items():
            idx = zones.sindex.query(_box(bounds), predicate="intersects")
            if not len(idx):
                continue
            zid = rasterize(((zones.geometry.iloc[i], i + 1) for i in idx), out_shape=(h, w), transform=t, fill=0, dtype="int32")
            ok = is_land & (zid > 0)
            z = zid[ok] - 1
            wz = weight[ok]
            for m in METRIC:
                acc[k][m][0] += np.bincount(z, weights=wz * values[m][ok], minlength=len(zones))
                acc[k][m][1] += np.bincount(z, weights=wz, minlength=len(zones))
    out = {}
    for k, zones in zone_sets.items():
        parts = [pd.DataFrame({"key": zones["key"].values, "lens": m, "num": acc[k][m][0], "den": acc[k][m][1]}) for m in METRIC]
        out[k] = _fill_small(pd.concat(parts, ignore_index=True), zones, tiles)
    out["ES"] = pd.DataFrame({"key": "ES", "lens": list(METRIC), "num": [total[m][0] for m in METRIC], "den": [total[m][1] for m in METRIC]})
    return out


def _fill_small(terms: pd.DataFrame, zones: gpd.GeoDataFrame, tiles: list[Path]) -> pd.DataFrame:
    """Zones smaller than a pixel get the elevation at their representative point (slope unknown)."""
    import rasterio

    empty = terms[(terms.lens == "elevation") & (terms.den <= 0)].key
    if empty.empty:
        return terms
    pts = zones.set_index("key").loc[empty].geometry.make_valid().representative_point()
    pts = pts[~pts.is_empty]
    found = {}
    for path in tiles:
        with rasterio.open(path) as src:
            b = src.bounds
            inside = [(k, p) for k, p in pts.items() if b.left <= p.x < b.right and b.bottom <= p.y < b.top and k not in found]
            for (k, _), v in zip(inside, src.sample([(p.x, p.y) for _, p in inside], masked=True)):
                if not np.ma.is_masked(v[0]):
                    found[k] = float(v[0])
    sel = (terms.lens == "elevation") & terms.key.isin(found)
    terms.loc[sel, "num"] = terms.loc[sel, "key"].map(found)
    terms.loc[sel, "den"] = 1.0
    return terms


def _box(b):
    from shapely.geometry import box

    return box(b.left, b.bottom, b.right, b.top)
