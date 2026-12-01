"""Build every file the web app reads.  Run:  uv run python -m spainciv.build"""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import shapely

from . import dem, osm
from . import fetch as fetch_mod
from .allocate import HEX_AREA_KM2, aggregate, municipal_weights, section_hex_shares
from .census import census_values
from .cities import CITY_MIN_POP, CITY_R, city_cells, mixed_pieces
from .export import clean, feature_collection, rounded_geometry, write_json
from .geometry import REPO, extract, in_frame, land_km2, load_sections, simplified_layers
from .hexgrid import FRAMES, HEX_R
from .ine import read_adrh, read_padron
from .lenses import (
    ADRH_INDICATORS, CAP, CENSO, DEMO, FUENTES, GINI, LENSES, PADRON, POP, RENTA, SECC, SECC21, SECC23, UMBRALES, VOTE23, VOTE26,
    check_unmatched, finalize, municipal_adrh_terms, municipal_terms, municipal_values, published_values, section_terms,
)
from .names import display_name
from .pyramid import pyramid_arrays, read_pyramids, write_pyramids, young_sex_terms
from .votes import election_pass
from .sources import SOURCES

OUT = REPO / "web" / "public" / "data"
ADRH_YEAR = "2024"
PYRAMID_YEAR = "2026"
ADRH_TABLES = (DEMO, RENTA, GINI, FUENTES, UMBRALES)
MARGIN_DOMAIN = [0, 20]  # winner lenses: points ahead of the runner-up, from pale (close) to full colour (20+)
PADRON_YEARS = ("2015", "2025")
_t0 = time.time()


def log(msg: str) -> None:
    print(f"[{time.time() - _t0:6.1f}s] {msg}", flush=True)


def percentile_domain(values, scale: str) -> list[float]:
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    if scale == "log":
        v = v[v > 0]
    if not v.size:  # no values at this level (a municipal lens on districts): the layer is not drawn
        return [0.0, 1.0]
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
    adrh = pd.concat([read_adrh(paths[s], year=ADRH_YEAR, indicators=ADRH_INDICATORS) for s in ADRH_TABLES], ignore_index=True)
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
    pyr = read_pyramids(paths[CAP], PYRAMID_YEAR)
    mterms = pd.concat([municipal_terms(padron, land_mun), young_sex_terms(pyr)], ignore_index=True)
    log(f"annual census {PYRAMID_YEAR}: {pyr.code.nunique()} municipalities, {int(pyr.people.sum())} people")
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

    census = census_values(paths[CENSO], load_sections(paths[SECC21]), sections, hexes_proj, cities["cells"], cities["split"])
    hex_vals = hex_vals.join(census["hex"], how="outer")
    mun_vals = mun_vals.join(census["mun"], how="outer")
    cities["vals"] = cities["vals"].join(census["city"], how="outer")
    national.update(census["national"])
    st = census["stats"]
    log(f"census 2021: {st['sections']} sections, {st['hiddenSections']} hidden, {st['placedPeople'] / st['people']:.5%} of people placed")

    layers = simplified_layers(extract(paths[SECC], paths[SECC].parent.parent.parent / "work" / "secciones_2025"),
                               fetch_mod.cache_dir() / "work" / "layers")
    log("simplified layers ready")

    mun_geo = gpd.read_file(layers["mun"], engine="pyogrio")
    dis = district_pass(layers["dis"], mun_geo, sections, projected, sec_pop, adrh, padron, mun_vals, cities["cells"])
    log(f"districts: {len(dis['geo'])} in {dis['geo'].CUMUN.nunique()} municipalities, {dis['geo'].name.notna().sum()} named")
    tiles = dem.fetch_tiles(dem.tile_names(mun_geo.geometry.bounds.itertuples(index=False)))
    zones = {
        "dis": gpd.GeoDataFrame({"key": dis["geo"].CDIST.values}, geometry=dis["geo"].geometry.values, crs=4326),
        "hex": gpd.GeoDataFrame({"key": hexes.hex.values}, geometry=hexes.geometry.values, crs=4326),
        "city": gpd.GeoDataFrame({"key": cities["cells"].hex.values}, geometry=cities["cells"].geometry.values, crs=4326),
        "mun": gpd.GeoDataFrame({"key": mun_geo.CUMUN.values}, geometry=mun_geo.geometry.values, crs=4326),
    }
    terr = {k: finalize(v, "key").pivot(index="key", columns="lens", values="value")
            for k, v in dem.zonal_terms(zones, mun_geo, tiles).items()}
    hex_vals = hex_vals.join(terr["hex"], how="outer")
    mun_vals = mun_vals.join(terr["mun"], how="outer")
    cities["vals"] = cities["vals"].join(terr["city"], how="outer")
    dis["vals"] = dis["vals"].combine_first(terr["dis"]).combine_first(census["dis"])
    single = ~dis["vals"].index.isin(dis["geo"].CDIST)
    for col in ("elevation", "slope"):  # one district = the municipality
        dis["vals"].loc[single, col] = dis["vals"].index[single].str[:5].map(mun_vals[col]).values
    national.update(terr["ES"].iloc[0].to_dict())
    log(f"terrain from {len(tiles)} DEM tiles")

    votes = election_pass(paths, sections, sec_pop, pieces, hexes_proj, cities, dis,
                          {"vote26": VOTE26, "vote23": VOTE23, "secc23": SECC23})
    hex_vals = hex_vals.join(votes["hex"], how="outer")
    mun_vals = mun_vals.join(votes["mun"], how="outer")
    cities["vals"] = cities["vals"].join(votes["city"], how="outer")
    dis["vals"] = dis["vals"].join(votes["dis"], how="outer")
    national.update(votes["national"])
    vs = votes["stats"]
    log(f"elections: 2026 {vs['municipalities26']} municipalities + {vs['districts26']} districts; "
        f"2023 {vs['sections23']} sections, {vs['placedVoters23'] / vs['electorate23']:.4%} of electors placed")
    for n in votes["notes"]["districts"] + votes["notes"]["names"]:
        log("   " + n)

    dec = {l.id: l.decimals for l in LENSES}
    write_hexes(hexes, hex_vals, hex_pop, top, dec)
    cities["cells"]["dd"] = cities["cells"].hex.map(dis["cell_district"])
    write_hexes(cities["cells"], cities["vals"], cities["pop"], cities["top"], dec, name="cities.geojson", decimals=5, land_dec=2, kind="city")
    muns = write_municipalities(layers["mun"], sections, padron, mun_vals, dec)
    write_districts(dis, dec)
    write_boundaries(layers)
    write_places(muns, sections, padron["2025"], dis)
    pyramid = write_pyramids(pyramid_arrays(pyr), OUT, PYRAMID_YEAR)
    write_meta(hexes, hex_vals, mun_vals, national, sterms, padron, unmatched, len(sections), cities, dis, census["stats"], votes, pyramid)
    log(f"wrote {OUT}")


def district_pass(raw: Path, mun_geo, sections, projected, sec_pop, adrh, padron, mun_vals, cells) -> dict:
    """Census districts of municipalities with several of them: geometry, values, OSM names.

    Section lenses use INE's published district values (no imputation). Population is
    the Padrón 2025 municipal figure spread by section population, as for hexagons;
    density divides it by district land. Population change has no district data.
    Single-district municipalities carry their municipal values into the colour domain.
    """
    geo = gpd.read_file(raw, engine="pyogrio")
    # 4-decimal rounding can leave self-touching rings; keep polygonal parts only. A tiny enclave
    # swallowed by simplification (e.g. 0706501, 0.4 km2) comes out empty: it keeps its values but no shape.
    geo["geometry"] = shapely.make_valid(geo.geometry.values, method="structure", keep_collapsed=False)
    count = geo.groupby("CUMUN").CDIST.transform("size")
    multi = geo[(count >= 2) & ~geo.geometry.is_empty].reset_index(drop=True)

    sec = sections.set_index("sec")
    sp = sec_pop.fillna(0.0).clip(lower=0.0)
    dpop = sp.groupby(sec.dist).sum()
    mpop = sp.groupby(sec.mun).sum()
    land = land_km2(projected, "dist")
    land_m = land_km2(projected, "mun")
    dmun = pd.Series(land.index.str[:5], index=land.index)
    share = (dpop.reindex(land.index).fillna(0) / dmun.map(mpop)).where(dmun.map(mpop) > 0, land / dmun.map(land_m))
    pop = dmun.map(padron["2025"].astype("Float64")).astype(float) * share
    dens = (pop / land).rename("density")

    vals = published_values(adrh, "dis").pivot(index="code", columns="lens", values="value")
    vals = vals.join(dens, how="outer")
    vals["change"] = np.nan
    vals = vals.reindex(land.index)
    single = ~vals.index.isin(multi.CDIST)
    filled = mun_vals.reindex(dmun[single].values)
    filled.index = vals.index[single]
    vals.loc[single] = filled.reindex(columns=vals.columns).values  # one district = the municipality

    proj = multi.to_crs(FRAMES["P"].crs).rename(columns={"CDIST": "dist"})
    names = pd.Series(dtype=object)
    shapes = osm.fetch_districts(mun_geo[mun_geo.CUMUN.isin(set(multi.CUMUN))][["CUMUN", "geometry"]])
    if shapes is not None:
        polys = osm.osm_polygons(json.loads(shapes.read_text())["elements"]).to_crs(FRAMES["P"].crs)
        polys["geometry"] = polys.geometry.make_valid()
        names = osm.match_names(proj, polys)
    multi["name"] = multi.CDIST.map(names)

    c = cells.to_crs(FRAMES["P"].crs)[["hex", "geometry"]]
    ov = gpd.overlay(c, proj[["dist", "geometry"]], how="intersection", keep_geom_type=True)
    ov["a"] = ov.area
    cell_district = ov.sort_values("a").groupby("hex").tail(1).set_index("hex").dist
    return {"geo": multi, "vals": vals, "pop": pop, "land": land, "cell_district": cell_district}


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
    return {"cells": cells, "vals": vals, "pop": pop, "top": top, "split": split, "mixed": mixed}


def lens_columns(l) -> list[str]:
    """The columns a lens writes: its value, plus the margin of a winner lens."""
    return [l.id, l.id + "m"] if l.scale == "categorical" else [l.id]


def write_values(kind: str, keys: list[str], vals: pd.DataFrame, dec: dict[str, int]) -> None:
    """Lens values of one layer, one file per lens group: data/v/{group}-{kind}.json.

    {"n": features, "values": {column: [value per feature]}}, in the order of the layer's
    GeoJSON features, so the app merges them by position and loads a group only when needed.
    """
    v = vals.reindex(keys)
    groups: dict[str, dict] = {}
    for l in LENSES:
        cols = groups.setdefault(l.group, {})
        for c in lens_columns(l):
            digits = 1 if c.endswith("m") and c != l.id else dec[l.id] + 1
            cols[c] = [clean(x, digits) for x in (v[c].tolist() if c in v else [None] * len(keys))]
    for group, cols in groups.items():
        write_json({"n": len(keys), "values": cols}, OUT / "v" / f"{group}-{kind}.json")


def write_hexes(hexes, hex_vals, hex_pop, top, dec, name: str = "hexes.geojson", decimals: int = 4, land_dec: int = 1,
                kind: str = "hex") -> None:
    feats = []
    for i, row in enumerate(hexes.itertuples()):
        props = {"h": row.hex, "f": row.frame, "land": clean(row.land_km2, land_dec), "pop": clean(round(hex_pop.get(row.hex, 0.0)))}
        props["m"] = top.get(row.hex, "")
        if "dd" in hexes:
            props["dd"] = row.dd if isinstance(row.dd, str) else None
        feats.append({"type": "Feature", "id": i, "properties": props, "geometry": rounded_geometry(row.geometry, decimals)})
    write_json(feature_collection(feats), OUT / name)
    write_values(kind, list(hexes.hex), hex_vals, dec)


def write_municipalities(raw: Path, sections, padron, mun_vals, dec) -> gpd.GeoDataFrame:
    g = gpd.read_file(raw, engine="pyogrio")
    names = sections.groupby("mun").nmun.first()
    feats = []
    for row in g.itertuples():
        code = row.CUMUN
        props = {"c": code, "n": display_name(names[code]), "p": row.CPRO, "pop": clean(padron["2025"].get(code))}
        feats.append({"type": "Feature", "id": int(code), "properties": props, "geometry": rounded_geometry(row.geometry, 4)})
    write_json(feature_collection(feats), OUT / "municipalities.geojson")
    write_values("mun", list(g.CUMUN), mun_vals, dec)
    g["name"] = [display_name(names[c]) for c in g.CUMUN]
    return g


def write_districts(dis, dec) -> None:
    feats = []
    for row in dis["geo"].itertuples():
        code = row.CDIST
        props = {"c": code, "n": row.name if isinstance(row.name, str) else None, "m": row.CUMUN, "d": row.CDIS,
                 "pop": clean(round(dis["pop"].get(code, 0.0))), "land": clean(dis["land"].get(code), 2)}
        feats.append({"type": "Feature", "id": int(code), "properties": props, "geometry": rounded_geometry(row.geometry, 4)})
    write_json(feature_collection(feats), OUT / "districts.geojson")
    write_values("dis", list(dis["geo"].CDIST), dis["vals"], dec)


def write_boundaries(layers) -> None:
    feats = []
    for level in ("prov", "ca"):
        g = gpd.read_file(layers[level], engine="pyogrio")
        feats += [{"type": "Feature", "properties": {"l": level}, "geometry": rounded_geometry(geom, 4)} for geom in g.geometry]
    write_json(feature_collection(feats), OUT / "boundaries.geojson")


def write_places(muns: gpd.GeoDataFrame, sections, pop2025: pd.Series, dis) -> None:
    """[code, name, prov, lon, lat, minx, miny, maxx, maxy, pop2025] per municipality; named districts likewise
    ([code, name, municipality, ...]) for search and labels."""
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
        "districts": district_rows(dis),
    }, OUT / "places.json")


def district_rows(dis) -> list:
    g = dis["geo"]
    pts = g.geometry.representative_point()
    return sorted(
        [[r.CDIST, r.name if isinstance(r.name, str) else None, r.CUMUN, round(p.x, 4), round(p.y, 4),
          *[round(float(b), 4) for b in r.geometry.bounds], clean(round(dis["pop"].get(r.CDIST, 0.0)))]
         for r, p in zip(g.itertuples(), pts)],
        key=lambda x: x[0],
    )


def write_meta(hexes, hex_vals, mun_vals, national, sterms, padron, unmatched, n_sections, cities, dis, census, votes, pyramid) -> None:
    multi = dis["vals"].reindex(dis["geo"].CDIST)
    manifest = {e["id"]: e for e in json.loads(fetch_mod.MANIFEST.read_text())}
    imputed = sterms.groupby("lens").imputed.sum()
    lenses = []
    for l in LENSES:
        lenses.append({
            "id": l.id, "group": l.group, "unit": l.unit, "scale": l.scale, "decimals": l.decimals,
            "level": l.level, "year": l.year, "sources": list(l.sources),
            "national": clean(national.get(l.id), l.decimals + 2),
            "domain": {k: MARGIN_DOMAIN for k in ("hex", "mun", "city", "dis")} if l.scale == "categorical" else {
                "hex": [clean(x, l.decimals + 2) for x in percentile_domain(hex_vals.get(l.id, []), l.scale)],
                "mun": [clean(x, l.decimals + 2) for x in percentile_domain(mun_vals.get(l.id, []), l.scale)],
                "city": [clean(x, l.decimals + 2) for x in percentile_domain(cities["vals"].get(l.id, []), l.scale)],
                "dis": [clean(x, l.decimals + 2) for x in percentile_domain(dis["vals"].get(l.id, []), l.scale)],
            },
            "coverage": {"hex": int(hex_vals[l.id].notna().sum()), "mun": int(mun_vals[l.id].notna().sum()),
                         "city": int(cities["vals"][l.id].notna().sum()),
                         "dis": int(multi[l.id].notna().sum()) if l.id in multi else 0},
            "imputedSections": int(imputed.get(l.id, 0)) if l.indicator else None,  # only the income atlas imputes
        })
    write_json({
        "generated": dt.date.today().isoformat(),
        "hex": {"sizeKm": 2 * HEX_R / 1000, "areaKm2": round(HEX_AREA_KM2, 2), "count": len(hexes),
                "frames": {k: v.crs for k, v in FRAMES.items()}},
        "city": {"sizeKm": 2 * CITY_R / 1000, "areaKm2": round(3 * np.sqrt(3) / 2 * (CITY_R / 1000) ** 2, 3),
                 "count": len(cities["cells"]), "minPop": CITY_MIN_POP, "parents": len(cities["split"])},
        "districts": {"count": len(dis["geo"]), "named": int(dis["geo"].name.notna().sum()),
                      "municipalities": int(dis["geo"].CUMUN.nunique()), "all": int(len(dis["vals"]))},
        "census": census,
        "pyramid": pyramid,
        "elections": {**votes["stats"], "nationalMargin26": clean(national.get("win26m"), 2),
                      "nationalMargin23": clean(national.get("win23m"), 2),
                      "parties": sorted({str(v) for f in (hex_vals, mun_vals, cities["vals"], dis["vals"])
                                         for c in ("win26", "win23", "flip") if c in f for v in f[c].dropna().unique()} - {"="})},
        "totals": {
            "population": int(padron["2025"].dropna().sum()),
            "municipalities": int(mun_vals.index.size),
            "sections": n_sections,
            "unmatchedPadronCodes": unmatched,
        },
        "lenses": lenses,
        "sources": [{**manifest[s], "manual": SOURCES[s].manual} if s in SOURCES else manifest[s]
                    for s in [*SOURCES, dem.DEM_ID, osm.OSM_ID] if s in manifest],
    }, OUT / "meta.json")


if __name__ == "__main__":
    main()
