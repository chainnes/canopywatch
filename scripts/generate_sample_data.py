#!/usr/bin/env python3
"""Generate clearly labeled sample/synthetic Philippine forest GIS datasets."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIRS = [ROOT / "data" / "sample", ROOT / "frontend" / "data"]

# Approximate centroids of well-known Philippine forest landscapes.
# Polygons are simplified synthetic envelopes, not official boundaries.
ZONES = [
    {
        "zone_id": "ph-palawan-cleopatra",
        "name": "Cleopatra's Needle Forest Watershed",
        "island_group": "Luzon",
        "province": "Palawan",
        "watershed": "Puerto Princesa-Cleopatra Watershed",
        "land_cover": "closed tropical forest",
        "centroid": (118.695, 9.955),
        "radius": (0.18, 0.22),
        "area_ha": 41200,
        "scenario": "stable_high",
        "seed": 11,
    },
    {
        "zone_id": "ph-nsnp-sierra-madre",
        "name": "Northern Sierra Madre Natural Park",
        "island_group": "Luzon",
        "province": "Isabela",
        "watershed": "Northern Sierra Madre Watershed",
        "land_cover": "lowland dipterocarp forest",
        "centroid": (122.245, 17.155),
        "radius": (0.16, 0.38),
        "area_ha": 359000,
        "scenario": "severe_recent_loss",
        "seed": 22,
    },
    {
        "zone_id": "ph-aurora-sierra-madre",
        "name": "Aurora Sierra Madre Watershed",
        "island_group": "Luzon",
        "province": "Aurora",
        "watershed": "Aurora Pacific Watershed",
        "land_cover": "montane and lowland forest",
        "centroid": (121.545, 15.755),
        "radius": (0.14, 0.20),
        "area_ha": 68400,
        "scenario": "gradual_decline",
        "seed": 33,
    },
    {
        "zone_id": "ph-mt-pulag-agno",
        "name": "Mount Pulag Upper Agno Watershed",
        "island_group": "Luzon",
        "province": "Benguet",
        "watershed": "Upper Agno Watershed",
        "land_cover": "mossy montane forest",
        "centroid": (120.895, 16.595),
        "radius": (0.12, 0.12),
        "area_ha": 22800,
        "scenario": "stable_mossy",
        "seed": 44,
    },
    {
        "zone_id": "ph-samar-island",
        "name": "Samar Island Natural Park",
        "island_group": "Visayas",
        "province": "Samar",
        "watershed": "Samar Island Interior Watershed",
        "land_cover": "lowland tropical forest",
        "centroid": (125.155, 12.045),
        "radius": (0.22, 0.20),
        "area_ha": 33300,
        "scenario": "recovering",
        "seed": 55,
    },
    {
        "zone_id": "ph-mt-kitanglad",
        "name": "Mount Kitanglad Range Watershed",
        "island_group": "Mindanao",
        "province": "Bukidnon",
        "watershed": "Kitanglad-Manupali Watershed",
        "land_cover": "montane forest",
        "centroid": (124.915, 8.125),
        "radius": (0.16, 0.14),
        "area_ha": 47300,
        "scenario": "abrupt_clearing",
        "seed": 66,
    },
    {
        "zone_id": "ph-mt-apo",
        "name": "Mount Apo Watershed",
        "island_group": "Mindanao",
        "province": "Davao del Sur",
        "watershed": "Mount Apo-Davao Watershed",
        "land_cover": "montane and mossy forest",
        "centroid": (125.275, 6.985),
        "radius": (0.15, 0.14),
        "area_ha": 54900,
        "scenario": "seasonal_stable",
        "seed": 77,
    },
    {
        "zone_id": "ph-agusan-marsh",
        "name": "Agusan Marsh Forest Buffer",
        "island_group": "Mindanao",
        "province": "Agusan del Sur",
        "watershed": "Agusan Marsh Buffer Watershed",
        "land_cover": "freshwater swamp forest",
        "centroid": (125.905, 8.285),
        "radius": (0.18, 0.16),
        "area_ha": 19200,
        "scenario": "moderate_decline",
        "seed": 88,
    },
]


def month_range(start: str, end: str) -> list[str]:
    year, month = map(int, start.split("-"))
    end_year, end_month = map(int, end.split("-"))
    out = []
    while (year, month) <= (end_year, end_month):
        out.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            month = 1
            year += 1
    return out


MONTHS = month_range("2024-01", "2026-11")


def polygon_around(lon: float, lat: float, rx: float, ry: float, seed: int, n: int = 11) -> list[list[float]]:
    rng = random.Random(seed)
    ring = []
    for i in range(n):
        angle = 2 * math.pi * i / n
        jitter = 0.78 + rng.random() * 0.38
        ring.append(
            [
                round(lon + math.cos(angle) * rx * jitter, 5),
                round(lat + math.sin(angle) * ry * jitter, 5),
            ]
        )
    ring.append(ring[0])
    return ring


def seasonal(month_index: int, amplitude: float) -> float:
    # Wet-season green-up peak around August in much of the Philippines.
    return amplitude * math.sin((month_index - 2) / 12 * 2 * math.pi)


def ndvi_for(scenario: str, i: int, rng: random.Random) -> float:
    noise = rng.uniform(-0.008, 0.008)
    if scenario == "stable_high":
        value = 0.802 + seasonal(i, 0.018) + noise
    elif scenario == "stable_mossy":
        value = 0.712 + seasonal(i, 0.014) + noise
    elif scenario == "seasonal_stable":
        value = 0.768 + seasonal(i, 0.028) + noise
    elif scenario == "gradual_decline":
        value = 0.748 + seasonal(i, 0.016) - i * 0.0024 + noise
    elif scenario == "moderate_decline":
        value = 0.688 + seasonal(i, 0.020) - i * 0.0021 + noise
    elif scenario == "recovering":
        if i < 8:
            value = 0.742 - i * 0.016 + noise
        elif i < 16:
            value = 0.618 + (i - 8) * 0.014 + noise
        else:
            value = 0.738 + seasonal(i, 0.015) + noise
    elif scenario == "severe_recent_loss":
        if i < 24:
            value = 0.762 + seasonal(i, 0.016) + noise
        else:
            value = 0.748 - (i - 23) * 0.022 + noise
    elif scenario == "abrupt_clearing":
        if i < 28:
            value = 0.734 + seasonal(i, 0.015) + noise
        else:
            value = 0.712 - (i - 27) * 0.038 + noise
    else:
        raise ValueError(scenario)
    return round(min(0.92, max(0.18, value)), 4)


def evi_from_ndvi(ndvi: float, rng: random.Random) -> float:
    # EVI is typically lower than NDVI in dense tropical canopy.
    return round(min(0.85, max(0.12, ndvi * 0.82 - 0.02 + rng.uniform(-0.006, 0.006))), 4)


def build_geojson() -> dict:
    features = []
    for zone in ZONES:
        lon, lat = zone["centroid"]
        rx, ry = zone["radius"]
        ring = polygon_around(lon, lat, rx, ry, zone["seed"])
        features.append(
            {
                "type": "Feature",
                "id": zone["zone_id"],
                "properties": {
                    "zone_id": zone["zone_id"],
                    "name": zone["name"],
                    "island_group": zone["island_group"],
                    "province": zone["province"],
                    "watershed": zone["watershed"],
                    "land_cover": zone["land_cover"],
                    "area_ha": zone["area_ha"],
                    "centroid_lon": lon,
                    "centroid_lat": lat,
                    "data_label": "sample/synthetic",
                    "disclaimer": "Simplified synthetic envelope for demo mapping. Not an official boundary.",
                },
                "geometry": {"type": "Polygon", "coordinates": [ring]},
            }
        )
    return {
        "type": "FeatureCollection",
        "name": "canopywatch_sample_philippine_forest_zones",
        "crs_note": "WGS84 lon/lat",
        "data_label": "sample/synthetic",
        "disclaimer": (
            "SAMPLE/SYNTHETIC DATA. Not official DENR, NAMRIA, NASA, USGS, or Copernicus data. "
            "Polygons are simplified demo envelopes around real landscape names."
        ),
        "features": features,
    }


def build_timeseries() -> dict:
    series = {}
    for zone in ZONES:
        rng = random.Random(zone["seed"] + 100)
        observations = []
        for i, month in enumerate(MONTHS):
            ndvi = ndvi_for(zone["scenario"], i, rng)
            evi = evi_from_ndvi(ndvi, rng)
            observations.append(
                {
                    "observed_on": f"{month}-15",
                    "ndvi": ndvi,
                    "evi": evi,
                    "cloud_fraction": round(rng.uniform(0.02, 0.18), 3),
                    "source": "synthetic-sentinel-like-monthly-composite",
                }
            )
        series[zone["zone_id"]] = observations
    return {
        "data_label": "sample/synthetic",
        "disclaimer": (
            "SAMPLE/SYNTHETIC NDVI/EVI TIME SERIES. Values imitate tropical forest "
            "monthly composites for pipeline testing. They are not satellite retrievals."
        ),
        "index_notes": {
            "ndvi": "Normalized Difference Vegetation Index, demo range about 0.2-0.9",
            "evi": "Enhanced Vegetation Index, demo companion series",
            "cadence": "monthly composites from 2024-01 through 2026-11",
        },
        "series": series,
    }


def main() -> None:
    geojson = build_geojson()
    timeseries = build_timeseries()
    for directory in OUT_DIRS:
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "forest_zones.geojson").write_text(json.dumps(geojson, indent=2) + "\n", encoding="utf-8")
        (directory / "ndvi_timeseries.json").write_text(json.dumps(timeseries, indent=2) + "\n", encoding="utf-8")
        readme = directory / "README.md"
        if directory != ROOT / "data" / "sample":
            readme.write_text(
                "# Sample / synthetic dashboard data\n\n"
                "Copies of the CanopyWatch sample/synthetic GeoJSON and NDVI/EVI series "
                "so the Cloudflare Pages dashboard can render a map without a live API.\n",
                encoding="utf-8",
            )
    print(f"Wrote {len(ZONES)} zones and {len(MONTHS)} months of sample/synthetic series.")


if __name__ == "__main__":
    main()
