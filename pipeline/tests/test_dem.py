"""Terrain terms on a synthetic DEM tile."""

import geopandas as gpd
import numpy as np
import pytest
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box

from spainciv.dem import slope_pct, tile_name, tile_names, zonal_terms


def test_tile_names():
    assert tile_name(40, -4) == "Copernicus_DSM_COG_30_N40_00_W004_00_DEM"
    assert tile_name(28, -16) == "Copernicus_DSM_COG_30_N28_00_W016_00_DEM"
    assert tile_names([(-3.9, 40.2, -3.1, 40.9)]) == ["Copernicus_DSM_COG_30_N40_00_W004_00_DEM"]
    assert len(tile_names([(-4.5, 40.5, -3.5, 41.5)])) == 4


def test_slope_of_a_plane():
    res = 1 / 1200  # 3 arc-seconds
    lat = np.full(50, 0.0)  # at the equator a pixel is ~92.6 m square
    elev = np.tile(np.arange(50) * 9.26, (50, 1))  # +9.26 m per pixel eastwards: 10% grade
    assert slope_pct(elev, lat, res)[10:40, 10:40] == pytest.approx(10.0, rel=1e-3)


@pytest.fixture
def tile(tmp_path):
    n = 120
    elev = np.full((n, n), 500.0, dtype="float32")
    elev[:, n // 2:] = 1000.0
    path = tmp_path / "t.tif"
    with rasterio.open(path, "w", driver="GTiff", width=n, height=n, count=1, dtype="float32",
                       crs="EPSG:4326", transform=from_origin(-4.0, 41.0, 1 / n, 1 / n), nodata=-9999) as dst:
        dst.write(elev, 1)
    return path


def test_zonal_means_are_area_weighted_and_land_only(tile):
    zones = gpd.GeoDataFrame({"key": ["west", "east", "tiny"]},
                             geometry=[box(-4.0, 40.0, -3.5, 41.0), box(-3.5, 40.0, -3.0, 41.0), box(-3.2001, 40.5, -3.2, 40.5001)],
                             crs=4326)
    land = gpd.GeoDataFrame(geometry=[box(-4.0, 40.0, -3.0, 40.5)], crs=4326)  # only the southern half is land
    out = zonal_terms({"z": zones.iloc[:2]}, land, [tile])
    t = out["z"].set_index(["key", "lens"])
    assert t.loc[("west", "elevation")].num / t.loc[("west", "elevation")].den == pytest.approx(500.0)
    assert t.loc[("east", "elevation")].num / t.loc[("east", "elevation")].den == pytest.approx(1000.0)
    es = out["ES"].set_index("lens").loc["elevation"]
    assert es.num / es.den == pytest.approx(750.0, rel=1e-3)
    # a zone smaller than a pixel still gets an elevation, sampled at its point
    tiny = zonal_terms({"z": zones}, gpd.GeoDataFrame(geometry=[box(-4, 40, -3, 41)], crs=4326), [tile])["z"]
    row = tiny[(tiny.key == "tiny") & (tiny.lens == "elevation")].iloc[0]
    assert row.num / row.den == pytest.approx(1000.0)
