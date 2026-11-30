"""Write compact GeoJSON/JSON for the web app."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import mapping


def clean(v, decimals: int | None = None):
    """JSON-safe scalar: NaN/None -> None, numpy -> python, optional rounding."""
    if v is None:
        return None
    if isinstance(v, (np.floating, float)):
        if math.isnan(v):
            return None
        v = float(v)
        return round(v, decimals) if decimals is not None else v
    if isinstance(v, np.integer):
        return int(v)
    return v


def rounded_geometry(geom, decimals: int = 5) -> dict:
    geom = shapely.transform(geom, lambda c: np.round(c, decimals))
    return mapping(geom)


def write_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False))


def feature_collection(features: list[dict]) -> dict:
    return {"type": "FeatureCollection", "features": features}
