"""Reusable map helpers for the user's scientific figure standards."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap


GLOBAL_MAP_RAMP = [
    "#015D55",
    "#52928A",
    "#79B0A1",
    "#CCD9CF",
    "#FFE4E1",
    "#FFA07A",
    "#FF6347",
    "#8B0000",
]

SUBMISSION_FORMATS = ("png", "tiff", "pdf")


def global_continuous_cmap(name: str = "user_global_continuous", n: int = 256):
    return LinearSegmentedColormap.from_list(name, GLOBAL_MAP_RAMP, N=n)


def global_classified_cmap(boundaries):
    cmap = ListedColormap(GLOBAL_MAP_RAMP)
    norm = BoundaryNorm(boundaries, cmap.N)
    return cmap, norm


def read_clean_raster(path: str | Path, *, mask_negative: bool = False):
    """Read a single-band raster and return clean data plus source metadata."""
    import rasterio

    with rasterio.open(path) as src:
        data = src.read(1, masked=True).astype(float).filled(np.nan)
        meta = {
            "bounds": src.bounds,
            "crs": src.crs,
            "transform": src.transform,
            "nodata": src.nodata,
            "height": src.height,
            "width": src.width,
            "profile": src.profile.copy(),
        }
    nodata = meta["nodata"]
    clean = np.where(np.isnan(data) | np.isinf(data), np.nan, data)
    if nodata is not None:
        clean = np.where(data == nodata, np.nan, clean)
    if mask_negative:
        clean = np.where(clean < 0, np.nan, clean)
    return clean, meta


def lonlat_mesh(bounds, height: int, width: int):
    """Return pixel centers for a north-up rectilinear lon/lat raster.

    Bounds are outer cell edges, not center coordinates. For GeoTIFF metadata,
    use raster_lonlat_edges to validate the CRS and affine first.
    """
    if height < 1 or width < 1:
        raise ValueError("Raster shape must be positive")
    lon_min, lat_min, lon_max, lat_max = bounds
    if not lon_min < lon_max or not lat_min < lat_max:
        raise ValueError("Raster bounds must be ordered")
    dx = (lon_max - lon_min) / width
    dy = (lat_max - lat_min) / height
    lons = lon_min + (np.arange(width) + 0.5) * dx
    lats = lat_max - (np.arange(height) + 0.5) * dy
    return np.meshgrid(lons, lats)


def raster_lonlat_edges(meta):
    """Return 1-D edge coordinates for pcolormesh(shading='flat').

    Reject unsupported CRS/affines rather than silently plotting metres as
    degrees. Reproject/normalize upstream with variable-appropriate resampling.
    """
    crs = meta["crs"]
    if crs is None or crs.to_epsg() != 4326:
        raise ValueError("Global lon/lat template requires EPSG:4326; reproject first")
    t = meta["transform"]
    if t.b != 0 or t.d != 0 or t.a <= 0 or t.e >= 0:
        raise ValueError("Template requires north-up, unrotated raster; warp first")
    h, w = meta["height"], meta["width"]
    if h < 1 or w < 1:
        raise ValueError("Raster shape must be positive")
    x = t.c + np.arange(w + 1) * t.a
    y = t.f + np.arange(h + 1) * t.e
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("Nonfinite raster coordinates")
    tol = 1e-7
    if x[0] < -180 - tol or x[-1] > 180 + tol or y[-1] < -90 - tol or y[0] > 90 + tol:
        raise ValueError("Normalize lon/lat bounds to [-180, 180], [-90, 90] first")
    return x, y


def remove_colorbar_text(cbar) -> None:
    """Hide colorbar text while preserving tick positions and label space."""
    for label in (cbar.ax.xaxis.label, cbar.ax.yaxis.label):
        label.set_alpha(0)
        label.set_color((0, 0, 0, 0))
    for text in cbar.ax.get_xticklabels() + cbar.ax.get_yticklabels():
        text.set_alpha(0)
        text.set_color((0, 0, 0, 0))
    for text in (cbar.ax.xaxis.get_offset_text(), cbar.ax.yaxis.get_offset_text(), *cbar.ax.texts):
        text.set_alpha(0)
        text.set_color((0, 0, 0, 0))


def save_map(fig, output_base: str | Path, *, version: str, formats: Iterable[str] = SUBMISSION_FORMATS, dpi: int = 300):
    output_base = Path(output_base)
    output_base.parent.mkdir(parents=True, exist_ok=True)
    saved = []
    for ext in formats:
        path = output_base.with_name(f"{output_base.name}_{version}.{ext.lstrip('.')}")
        kwargs = {"bbox_inches": "tight", "facecolor": "white"}
        if ext.lower() in {"png", "jpg", "jpeg", "tif", "tiff"}:
            kwargs["dpi"] = dpi
        fig.savefig(path, **kwargs)
        saved.append(path)
    return saved
