"""Census-section geometry: loading, frames, equal-area land, and simplified display layers."""

from __future__ import annotations

import subprocess
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

from .hexgrid import FRAMES

CANARY_PROVINCES = {"35", "38"}
REPO = Path(__file__).resolve().parents[3]
MAPSHAPER = REPO / "web" / "node_modules" / ".bin" / "mapshaper-xl"
SIMPLIFY = "3%"  # Visvalingam, topology-preserving: shared borders stay shared


def load_sections(zip_path: Path) -> gpd.GeoDataFrame:
    shp = extract(zip_path, zip_path.parent.parent.parent / "work" / zip_path.stem.replace("seccionado", "secciones"))
    cols = {"CUSEC": "sec", "CUMUN": "mun", "CDIS": "dis", "CPRO": "prov", "CCA": "ca", "NMUN": "nmun", "NPRO": "nprov", "NCA": "nca"}
    g = gpd.read_file(shp, engine="pyogrio", columns=list(cols)).rename(columns=cols)
    g["dist"] = g.mun + g.dis  # 7-digit census district code
    g["frame"] = np.where(g.prov.isin(CANARY_PROVINCES), "C", "P")
    return g


def extract(zip_path: Path, workdir: Path) -> Path:
    """Unzip the shapefile members flat into workdir (names reduced to basenames)."""
    workdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf:
        for info in zf.infolist():
            name = Path(info.filename.replace("\\", "/")).name
            if not name or info.is_dir():
                continue
            target = workdir / name
            if not target.exists() or target.stat().st_size != info.file_size:
                target.write_bytes(zf.read(info))
    return next(workdir.glob("*.shp"))


def in_frame(sections: gpd.GeoDataFrame, frame: str, simplify_m: float = 10.0) -> gpd.GeoDataFrame:
    """Sections of one frame in its equal-area CRS, lightly simplified for fast overlay.

    simplify_m=0 keeps every vertex (and repairs invalid rings), for overlays between
    two section maps whose shared borders must stay identical.
    """
    s = sections[sections.frame == frame][["sec", "mun", "dist", "geometry"]].to_crs(FRAMES[frame].crs)
    s["geometry"] = s.geometry.simplify(simplify_m, preserve_topology=True) if simplify_m else s.geometry.make_valid()
    return s.reset_index(drop=True)


def land_km2(projected: list[gpd.GeoDataFrame], key: str) -> pd.Series:
    """Equal-area land per `key` (e.g. 'mun') from frame-projected sections."""
    parts = [pd.Series(p.geometry.area.values / 1e6, index=p[key].values) for p in projected]
    return pd.concat(parts).groupby(level=0).sum()


def simplified_layers(shp: Path, outdir: Path) -> dict[str, Path]:
    """Dissolve sections into census districts, simplify, then derive municipalities and borders.

    Municipalities are dissolved from the simplified districts, and province and
    community borders from the municipalities, so every layer shares the same
    topology. Output is WGS84 GeoJSON.
    """
    outdir.mkdir(parents=True, exist_ok=True)
    dis = outdir / "districts_raw.geojson"
    mun = outdir / "municipalities_raw.geojson"
    run = lambda *args: subprocess.run([str(MAPSHAPER), "8gb", *args], check=True, capture_output=True)  # noqa: E731
    run("-i", str(shp), "-each", "CDIST=CUMUN+CDIS", "-dissolve", "CDIST", "copy-fields=CUMUN,CDIS,CPRO,CCA",
        "-proj", "wgs84", "-simplify", SIMPLIFY, "keep-shapes",
        "-o", "format=geojson", "precision=0.0001", str(dis))
    run("-i", str(dis), "-dissolve", "CUMUN", "copy-fields=CPRO,CCA", "-o", "format=geojson", "precision=0.0001", str(mun))
    out = {"dis": dis, "mun": mun}
    for field, name in (("CPRO", "prov"), ("CCA", "ca")):
        path = outdir / f"{name}_lines.geojson"
        run("-i", str(mun), "-dissolve", field, "-innerlines", "-o", "format=geojson", "precision=0.0001", str(path))
        out[name] = path
    return out
