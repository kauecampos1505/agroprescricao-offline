"""Testes do pipeline completo e da CLI no talhão de demonstração."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from agroprescricao.demo import campo_demo, gerar_campo_demo
from agroprescricao.pipeline import analisar_campo, zonas_geojson


def test_campo_demo_deterministico():
    a = gerar_campo_demo()
    b = gerar_campo_demo()
    assert np.array_equal(a.nir, b.nir)
    assert np.array_equal(a.vermelho, b.vermelho)
    assert a.area_ha == pytest.approx(24.5)


def test_pipeline_completo():
    analise = analisar_campo(campo_demo())
    assert analise["campo"]["area_ha"] == pytest.approx(24.5)
    assert len(analise["zonas"]) == 3
    assert sum(z["area_ha"] for z in analise["zonas"]) == pytest.approx(24.5)
    assert len(analise["prescricao"]) == 3
    assert analise["prescricao_resumo"]["volume_total_litros"] > 0
    assert analise["missao"]["waypoints"] > 0
    assert analise["economia"]["volume_uniforme_litros"] > 0
    assert -1.0 <= analise["ndvi"]["media"] <= 1.0


def test_zonas_geojson():
    analise = analisar_campo(campo_demo())
    geojson = zonas_geojson(analise)
    assert geojson["type"] == "FeatureCollection"
    assert len(geojson["features"]) == 3
    for feature in geojson["features"]:
        assert feature["geometry"]["type"] == "MultiPolygon"
        assert feature["properties"]["zona"] in (1, 2, 3)


def test_cli_demo_gera_arquivos(tmp_path: Path):
    saida = tmp_path / "saida"
    resultado = subprocess.run(
        [
            sys.executable,
            "-m",
            "agroprescricao",
            "demo",
            "--out",
            str(saida),
        ],
        capture_output=True,
        text=True,
        cwd=Path(__file__).resolve().parent.parent,
        env={"PYTHONPATH": "src", "PATH": "/usr/bin:/bin"},
    )
    assert resultado.returncode == 0, resultado.stderr
    for nome in [
        "prescricao.json",
        "missao.waypoints",
        "missao_dji.csv",
        "talhao.geojson",
        "ndvi.npz",
        "relatorio-economia.md",
    ]:
        assert (saida / nome).exists(), f"faltou {nome}"
    prescricao = json.loads((saida / "prescricao.json").read_text(encoding="utf-8"))
    assert len(prescricao["zonas"]) == 3
    waypoints = (saida / "missao.waypoints").read_text(encoding="utf-8")
    assert waypoints.startswith("QGC WPL 110")
