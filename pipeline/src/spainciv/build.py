"""Build every file the web app reads.  Run:  uv run python -m spainciv.build"""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from . import dem
from . import fetch as fetch_mod
from .allocate import HEX_AREA_KM2, aggregate, municipal_weights, section_hex_shares
from .cities import CITY_MIN_POP, CITY_R, city_cells, mixed_pieces
from .export import clean, feature_collection, rounded_geometry, write_json
from .geometry import REPO, extract, in_frame, land_km2, load_sections, simplified_layers
from .hexgrid import FRAMES, HEX_R
from .ine import read_adrh, read_padron
from .lenses import (
    ADRH_INDICATORS, DEMO, GINI, LENSES, PADRON, POP, RENTA, SECC,
    check_unmatched, finalize, municipal_adrh_terms, municipal_terms, municipal_values, section_terms,
)
from .names import display_name
from .sources import SOURCES

OUT = REPO / "web" / "public" / "data"
ADRH_YEAR = "2024"
PADRON_YEARS = ("2015", "2025")
_t0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - _t0:6.1f}s] {msg}", flush=True)


def percentile_domain(values, scale: str) -> list[float]:
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    if scale == "log":
        v = v[v > 0]
    lo, hi = np.percentile(v, [2, 98])
    if scale == "diverging":
        m = max(abs(lo), abs(hi))
        return [-m, m]
    return [float(lo), float(hi)]


def national_values(*term_frames: pd.DataFrame) -> dict[str, float]:
    sums = pd.concat(term_frames).groupby("lens", as_index=False)[["num", "den"]].sum()
    sums["k"] = "ES"
    return finalize(sums, "k").set_index("lens").value.to_dict()


def top_municipalities(weights: pd.DataFrame, pop: pd.Series, n: int = 5) -> pd.Series:
    w = weights.copy()
    w["c"] = w.mun.map(pop.astype("Float64")).fillna(0).astype(float) * w.w
    w["share"] = w.c / w.groupby("hex").c.transform("sum").where(lambda s: s > 0, 1.0)
    w = w[w.share > 0].sort_values(["hex", "share"], ascending=[True, False]).groupby("hex").head(n)
    return w.groupby("hex").apply(lambda g: ",".join(f"{m}:{s:.3f}" for m, s in zip(g.mun, g.share)), include_groups=False)


def main() -> None:
    paths = {sid: fetch_mod.fetch(sid) for sid in SOURCES}
    log("sources ready")
    sections = load_sections(paths[SECC])
    adrh = pd.concat([read_adrh(paths[s], year=ADRH_YEAR, indicators=ADRH_INDICATORS) for s in (DEMO, RENTA, GINI)], ignore_index=True)
    padron = read_padron(paths[PADRON], years=PADRON_YEARS)
    log(f"read {len(sections)} sections, {len(adrh)} ADRH rows, {len(padron)} Padrón codes")

    sec_mun = sections.set_index("sec").mun
    sec_pop = adrh[(adrh.level == "sec") & (adrh.indicator == POP)].set_index("code").value.reindex(sec_mun.index)
    unmatched = check_unmatched(padron, set(sec_mun))

    pieces, hexes, projected, hexes_proj = [], [], [], {}
    for f in FRAMES:
        s = in_frame(sections, f)
        p, h = section_hex_shares(s, sec_pop, f)
        projected.append(s)
        pieces.append(p)
        hexes_proj[f] = h
        hexes.append(h.to_crs(4326))
    pieces = pd.concat(pieces, ignore_index=True)
    hexes = pd.concat(hexes, ignore_index=True)
    log(f"allocated to {len(hexes)} hexes ({len(pieces)} section pieces)")

    land_mun = land_km2(projected, "mun")
    weights = municipal_weights(pieces, sec_pop, sec_mun)
    sterms = section_terms(adrh, sec_mun)
    mterms = municipal_terms(padron, land_mun)
    agg = pd.concat([
        aggregate(sterms.rename(columns={"sec": "unit"}), pieces.rename(columns={"sec": "unit", "share": "w"})),
        aggregate(mterms, weights.rename(columns={"mun": "unit"})),
    ], ignore_index=True)
    dens = agg.lens == "density"
    hex_pop = agg[dens].set_index("hex").num
    agg.loc[dens, "den"] = agg.loc[dens, "hex"].map(hexes.set_index("hex").land_km2)
    hex_vals = finalize(agg, "hex").pivot(index="hex", columns="lens", values="value")
    mun_vals = pd.concat(
        [municipal_values(adrh), finalize(mterms, "unit").rename(columns={"unit": "mun"})], ignore_index=True
    ).pivot(index="mun", columns="lens", values="value")
    national = national_values(mterms, municipal_adrh_terms(adrh))
    top = top_municipalities(weights, padron["2025"])
    log("values computed")

    cities = city_pass(projected, hexes_proj, hex_pop, pieces, sec_pop, sec_mun, sterms, mterms, padron)
    log(f"city cells: {len(cities['cells'])} in {len(cities['split'])} split hexagons")

    layers = simplified_layers(extract(paths[SECC], paths[SECC].parent.parent.parent / "work" / "secciones_2025"),
                               fetch_mod.cache_dir() / "work" / "layers")
    log("simplified layers ready")

    mun_geo = gpd.read_file(layers["mun"], engine="pyogrio")
    tiles = dem.fetch_tiles(dem.tile_names(mun_geo.geometry.bounds.itertuples(index=False)))
    zones = {
        "hex": gpd.GeoDataFrame({"key": hexes.hex.values}, geometry=hexes.geometry.values, crs=4326),
        "city": gpd.GeoDataFrame({"key": cities["cells"].hex.values}, geometry=cities["cells"].geometry.values, crs=4326),
        "mun": gpd.GeoDataFrame({"key": mun_geo.CUMUN.values}, geometry=mun_geo.geometry.values, crs=4326),
    }
    terr = {k: finalize(v, "key").pivot(index="key", columns="lens", values="value")
            for k, v in dem.zonal_terms(zones, mun_geo, tiles).items()}
    hex_vals = hex_vals.join(terr["hex"], how="outer")
    mun_vals = mun_vals.join(terr["mun"], how="outer")
    cities["vals"] = cities["vals"].join(terr["city"], how="outer")
    national.update(terr["ES"].iloc[0].to_dict())
    log(f"terrain from {len(tiles)} DEM tiles")

    dec = {l.id: l.decimals for l in LENSES}
    write_hexes(hexes, hex_vals, hex_pop, top, dec)
    write_hexes(cities["cells"], cities["vals"], cities["pop"], cities["top"], dec, name="cities.geojson", decimals=5, land_dec=2)
    muns = write_municipalities(layers["mun"], sections, padron, mun_vals, dec)
    write_boundaries(layers)
    write_places(muns, sections, padron["2025"])
    write_meta(hexes, hex_vals, mun_vals, national, sterms, padron, unmatched, len(sections), cities)
    log(f"wrote {OUT}")


def city_pass(projected, hexes_proj, hex_pop, pieces, sec_pop, sec_mun, sterms, mterms, padron) -> dict:
    """Split every big hexagon with >= CITY_MIN_POP residents into ~1 km2 cells and value them."""
    split = set(hex_pop.index[hex_pop >= CITY_MIN_POP])
    fine, cells = [], []
    for f, s in zip(FRAMES, projected):
        parents = hexes_proj[f][hexes_proj[f].hex.isin(split)]
        if parents.empty:
            continue
        c = city_cells(parents, f)
        region = c.geometry.union_all()
        inside = s.iloc[s.sindex.query(region, predicate="intersects")]
        p, kept = section_hex_shares(inside, sec_pop, f, CITY_R, cells=c)
        fine.append(p)
        cells.append(kept.to_crs(4326))
    fine = pd.concat(fine, ignore_index=True)
    cells = pd.concat(cells, ignore_index=True)
    ids = set(cells.hex)
    mixed = mixed_pieces(pieces, fine, split)
    weights = municipal_weights(mixed, sec_pop, sec_mun)
    agg = pd.concat([
        aggregate(sterms.rename(columns={"sec": "unit"}), mixed.rename(columns={"sec": "unit", "share": "w"})),
        aggregate(mterms, weights.rename(columns={"mun": "unit"})),
    ], ignore_index=True)
    agg = agg[agg.hex.isin(ids)].copy()
    dens = agg.lens == "density"
    pop = agg[dens].set_index("hex").num
    agg.loc[dens, "den"] = agg.loc[dens, "hex"].map(cells.set_index("hex").land_km2)
    vals = finalize(agg, "hex").pivot(index="hex", columns="lens", values="value")
    top = top_municipalities(weights[weights.hex.isin(ids)], padron["2025"], n=3)
    return {"cells": cells, "vals": vals, "pop": pop, "top": top, "split": split}


def write_hexes(hexes, hex_vals, hex_pop, top, dec, name: str = "hexes.geojson", decimals: int = 4, land_dec: int = 1) -> None:
    feats = []
    for i, row in enumerate(hexes.itertuples()):
        props = {"h": row.hex, "f": row.frame, "land": clean(row.land_km2, land_dec), "pop": clean(round(hex_pop.get(row.hex, 0.0)))}
        vals = hex_vals.loc[row.hex] if row.hex in hex_vals.index else {}
        for l in LENSES:
            props[l.id] = clean(vals.get(l.id) if len(vals) else None, dec[l.id] + 1)
        props["m"] = top.get(row.hex, "")
        feats.append({"type": "Feature", "id": i, "properties": props, "geometry": rounded_geometry(row.geometry, decimals)})
    write_json(feature_collection(feats), OUT / name)


def write_municipalities(raw: Path, sections, padron, mun_vals, dec) -> gpd.GeoDataFrame:
    g = gpd.read_file(raw, engine="pyogrio")
    names = sections.groupby("mun").nmun.first()
    feats = []
    for row in g.itertuples():
        code = row.CUMUN
        props = {"c": code, "n": display_name(names[code]), "p": row.CPRO, "pop": clean(padron["2025"].get(code))}
        vals = mun_vals.loc[code] if code in mun_vals.index else {}
        for l in LENSES:
            props[l.id] = clean(vals.get(l.id) if len(vals) else None, dec[l.id] + 1)
        feats.append({"type": "Feature", "id": int(code), "properties": props, "geometry": rounded_geometry(row.geometry, 4)})
    write_json(feature_collection(feats), OUT / "municipalities.geojson")
    g["name"] = [display_name(names[c]) for c in g.CUMUN]
    return g


def write_boundaries(layers) -> None:
    feats = []
    for level in ("prov", "ca"):
        g = gpd.read_file(layers[level], engine="pyogrio")
        feats += [{"type": "Feature", "properties": {"l": level}, "geometry": rounded_geometry(geom, 4)} for geom in g.geometry]
    write_json(feature_collection(feats), OUT / "boundaries.geojson")


def write_places(muns: gpd.GeoDataFrame, sections, pop2025: pd.Series) -> None:
    """[code, name, prov, lon, lat, minx, miny, maxx, maxy, pop2025] per municipality."""
    pts = muns.geometry.representative_point()
    places = [
        [r.CUMUN, r.name, r.CPRO, round(p.x, 4), round(p.y, 4), *[round(float(b), 4) for b in r.geometry.bounds],
         clean(pop2025.get(r.CUMUN))]
        for r, p in zip(muns.itertuples(), pts)
    ]
    prov = sections.groupby("prov").agg(nprov=("nprov", "first"), ca=("ca", "first"))
    ca = sections.groupby("ca").nca.first()
    write_json({
        "provinces": {k: display_name(v) for k, v in prov.nprov.items()},
        "provinceCa": prov.ca.to_dict(),
        "communities": {k: display_name(v) for k, v in ca.items()},
        "places": sorted(places, key=lambda p: p[0]),
    }, OUT / "places.json")


def write_meta(hexes, hex_vals, mun_vals, national, sterms, padron, unmatched, n_sections, cities) -> None:
    manifest = {e["id"]: e for e in json.loads(fetch_mod.MANIFEST.read_text())}
    imputed = sterms.groupby("lens").imputed.sum()
    lenses = []
    for l in LENSES:
        lenses.append({
            "id": l.id, "group": l.group, "unit": l.unit, "scale": l.scale, "decimals": l.decimals,
            "level": l.level, "year": l.year, "sources": list(l.sources),
            "national": clean(national.get(l.id), l.decimals + 2),
            "domain": {
                "hex": [clean(x, l.decimals + 2) for x in percentile_domain(hex_vals.get(l.id, []), l.scale)],
                "mun": [clean(x, l.decimals + 2) for x in percentile_domain(mun_vals.get(l.id, []), l.scale)],
                "city": [clean(x, l.decimals + 2) for x in percentile_domain(cities["vals"].get(l.id, []), l.scale)],
            },
            "coverage": {"hex": int(hex_vals[l.id].notna().sum()), "mun": int(mun_vals[l.id].notna().sum()),
                         "city": int(cities["vals"][l.id].notna().sum())},
            "imputedSections": int(imputed.get(l.id, 0)),
        })
    write_json({
        "generated": dt.date.today().isoformat(),
        "hex": {"sizeKm": 2 * HEX_R / 1000, "areaKm2": round(HEX_AREA_KM2, 2), "count": len(hexes),
                "frames": {k: v.crs for k, v in FRAMES.items()}},
        "city": {"sizeKm": 2 * CITY_R / 1000, "areaKm2": round(3 * np.sqrt(3) / 2 * (CITY_R / 1000) ** 2, 3),
                 "count": len(cities["cells"]), "minPop": CITY_MIN_POP, "parents": len(cities["split"])},
        "totals": {
            "population": int(padron["2025"].dropna().sum()),
            "municipalities": int(mun_vals.index.size),
            "sections": n_sections,
            "unmatchedPadronCodes": unmatched,
        },
        "lenses": lenses,
        "sources": [manifest[s] for s in [*SOURCES, dem.DEM_ID] if s in manifest],
    }, OUT / "meta.json")


if __name__ == "__main__":
    main()
