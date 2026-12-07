<p align="center">
  <img src="assets/logo.png" alt="AgroPrescrição Offline" width="160" />
</p>

# AgroPrescrição Offline — English summary

<p align="center"><em>From satellite to drone, offline and in Portuguese.</em></p>

**Variable-rate spraying prescription for small and medium Brazilian farmers — from free Sentinel-2 satellite imagery, with a drone mission plan and a savings report. Offline, open-source (MIT).**

> Full documentation is in Portuguese ([README.md](README.md)). This file is a short English summary.

## What it does

1. **Satellite** — downloads free Sentinel-2 scenes from the [Copernicus Data Space](https://dataspace.copernicus.eu/) (free account), or uses a built-in synthetic demo field (no account, no drone, no internet needed).
2. **NDVI / NDRE** — vegetation indices from bands B04 (red), B05 (red edge) and B08 (NIR).
3. **Zones** — the field is split into 3 vigor zones by deterministic k-means: low vigor (higher dose), medium vigor (reference dose), high vigor (lower dose).
4. **Prescription** — each zone gets a multiplier over the reference dose (default: 1.25x / 1.0x / 0.70x, editable).
5. **Mission** — back-and-forth flight plan exported as MAVLink `.waypoints` (ArduPilot / Mission Planner / QGroundControl) and DJI CSV.
6. **Savings report** — uniform dose vs. variable rate, in liters and BRL (R$).

## Quickstart

```bash
git clone https://github.com/kauecampos1505/agroprescricao-offline.git
cd agroprescricao-offline
docker compose up
# open http://localhost:8000
```

Or with Python:

```bash
pip install -e ".[web]"
agroprescricao demo --out saida-demo   # full pipeline on the demo field
agroprescricao serve                    # local web app at http://127.0.0.1:8000
```

## Status

Core features work (NDVI, zoning, prescription, mission export, savings report, local web app, Copernicus download). Field validation with a real drone and an agronomist is on the roadmap. Demo data is **synthetic** — always validate doses with an agronomist and follow the product label before spraying.

## License

MIT. Author: **Kauê Cerqueira Martins Campos** (Feira de Santana, Bahia, Brazil).
