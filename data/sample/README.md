# Sample / synthetic remote-sensing data

These files are **sample/synthetic datasets** created for the CanopyWatch MVP.

They are **not** official DENR, NAMRIA, NASA, USGS, or Copernicus products.
They are **not** field measurements. Coordinates are approximate and simplified
for map display. NDVI and EVI values were generated to resemble tropical forest
canopy time series, including seasonal cycles and a few canopy-loss scenarios.

Use this data only to run the platform locally with zero spend and no API keys.

| File | Contents |
| --- | --- |
| `forest_zones.geojson` | Simplified Philippine forest watershed polygons |
| `ndvi_timeseries.json` | Monthly NDVI/EVI series per zone, 2024-01 through 2026-11 |

Regenerate with:

```bash
python3 scripts/generate_sample_data.py
```
