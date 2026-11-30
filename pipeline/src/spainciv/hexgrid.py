"""Pointy-top hexagon grid in axial coordinates on an equal-area projection.

Two frames, both Lambert azimuthal equal-area on the GRS80 ellipsoid (ETRS89):
'P' (peninsula, Balearics, Ceuta, Melilla) centred on Spain, and 'C' (Canary
Islands) centred on the islands. EPSG:3035 is centred on 52N 10E; that far
from Spain its hexagons come out visibly rotated and sheared, so each frame
gets its own centre. Areas are exact in every LAEA; only shape changes.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from shapely.geometry import Polygon

HEX_R = 6250.0  # circumradius in metres: 12.5 km corner to corner, ~101.47 km2
SQRT3 = math.sqrt(3.0)


@dataclass(frozen=True)
class Frame:
    id: str
    crs: str


FRAMES: dict[str, Frame] = {
    "P": Frame("P", "+proj=laea +lat_0=40 +lon_0=-3.5 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"),
    "C": Frame("C", "+proj=laea +lat_0=28.3 +lon_0=-15.6 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"),
}


def hex_id(frame: str, q: int, r: int) -> str:
    return f"{frame}{q}_{r}"


# Centres and vertices live on an integer lattice with steps (R*sqrt(3)/2, R/2).
# Computing every coordinate from integer lattice indices makes vertices shared by
# neighbouring hexes bit-identical, so overlays see clean shared edges.
_VERTEX_OFFSETS = [(1, -1), (1, 1), (0, 2), (-1, 1), (-1, -1), (0, -2)]


def _lattice(i: int, j: int, R: float) -> tuple[float, float]:
    return (i * (R * SQRT3 / 2.0), j * (R / 2.0))


def hex_center(q: int, r: int, R: float) -> tuple[float, float]:
    return _lattice(2 * q + r, 3 * r, R)


def hex_polygon(q: int, r: int, R: float) -> Polygon:
    i, j = 2 * q + r, 3 * r
    return Polygon([_lattice(i + di, j + dj, R) for di, dj in _VERTEX_OFFSETS])


def hexes_covering(bounds: tuple[float, float, float, float], R: float) -> list[tuple[int, int]]:
    """All (q, r) cells whose hexagon may intersect the bounding box (a superset)."""
    minx, miny, maxx, maxy = bounds
    r0 = math.floor(miny / (1.5 * R)) - 1
    r1 = math.ceil(maxy / (1.5 * R)) + 1
    cells = []
    for r in range(r0, r1 + 1):
        q0 = math.floor(minx / (SQRT3 * R) - r / 2.0) - 1
        q1 = math.ceil(maxx / (SQRT3 * R) - r / 2.0) + 1
        cells.extend((q, r) for q in range(q0, q1 + 1))
    return cells
