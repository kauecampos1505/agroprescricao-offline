"""Orquestração do pipeline completo de prescrição.

Uma análise é o encadeamento: bandas → NDVI → zonas → prescrição →
missão → economia. O resultado é um dicionário JSON-serializável
usado pela CLI, pelo web app e pelos exemplos.
"""

from __future__ import annotations

from dataclasses import asdict

import numpy as np

from agroprescricao import indices, mission
from agroprescricao.demo import CampoDemo
from agroprescricao.economy import calcular_economia
from agroprescricao.prescription import Prescricao
from agroprescricao.zones import zonagem


def analisar_campo(
    campo: CampoDemo,
    dose_referencia_l_ha: float = 100.0,
    preco_litro: float = 2.50,
    fatores_por_zona: dict[int, float] | None = None,
    largura_faixa_m: float = 5.0,
    altitude_m: float = 3.0,
    velocidade_ms: float = 5.0,
    n_zonas: int = 3,
) -> dict:
    """Roda o pipeline completo sobre um campo (bandas + polígono)."""
    mapa_ndvi = indices.ndvi(campo.nir, campo.vermelho)
    mapa_ndre = indices.ndre(campo.nir, campo.red_edge)
    rotulos, resumo_zonas = zonagem(mapa_ndvi, n_zonas=n_zonas)
    prescricao = Prescricao(
        dose_referencia_l_ha=dose_referencia_l_ha,
        fatores_por_zona=fatores_por_zona or {1: 1.25, 2: 1.0, 3: 0.7},
        preco_litro=preco_litro,
        zonas=resumo_zonas,
    )
    area_total_ha = round(sum(float(z["area_ha"]) for z in resumo_zonas), 2)
    economia = calcular_economia(prescricao, area_total_ha)
    rota = mission.gerar_rota(
        campo.poligono,
        largura_faixa_m=largura_faixa_m,
        altitude_m=altitude_m,
        velocidade_ms=velocidade_ms,
    )
    return {
        "campo": {
            "poligono": [list(p) for p in campo.poligono],
            "area_ha": area_total_ha,
            "linhas": campo.linhas,
            "colunas": campo.colunas,
            "resolucao_m": campo.resolucao_m,
            "origem": campo.origem,
        },
        "ndvi": indices.estatisticas(mapa_ndvi),
        "ndre": indices.estatisticas(mapa_ndre),
        "zonas": resumo_zonas,
        "prescricao": prescricao.tabela(),
        "prescricao_resumo": {
            "dose_referencia_l_ha": dose_referencia_l_ha,
            "volume_total_litros": prescricao.volume_total_litros(),
            "custo_total": prescricao.custo_total(),
        },
        "economia": asdict(economia),
        "missao": {
            **mission.resumo_missao(rota),
            "pontos": [
                {
                    "latitude": round(w.latitude, 7),
                    "longitude": round(w.longitude, 7),
                    "altitude_m": w.altitude_m,
                    "velocidade_ms": w.velocidade_ms,
                }
                for w in rota
            ],
        },
        "_rota": rota,
        "_ndvi": mapa_ndvi,
        "_rotulos": rotulos,
    }


def zonas_geojson(analise: dict) -> dict:
    """Zonas como GeoJSON (um polígono por zona, grade de 10 m).

    Para manter o arquivo leve, os pixels contíguos de cada zona são
    agrupados em células de 10 m e devolvidos como polígonos.
    """
    rotulos = analise["_rotulos"]
    poligono = analise["campo"]["poligono"]
    lons = [p[0] for p in poligono]
    lats = [p[1] for p in poligono]
    lon0, lat0 = min(lons), min(lats)
    linhas, colunas = rotulos.shape
    passo_lon = (max(lons) - lon0) / colunas
    passo_lat = (max(lats) - lat0) / linhas
    features = []
    cores = {0: "#d73027", 1: "#fee08b", 2: "#1a9850"}
    for zona in sorted(set(np.unique(rotulos).tolist()) - {-1}):
        celulas = []
        for i in range(linhas):
            for j in range(colunas):
                if int(rotulos[i, j]) == zona:
                    x0 = lon0 + j * passo_lon
                    y0 = lat0 + i * passo_lat
                    celulas.append(
                        [
                            [x0, y0],
                            [x0 + passo_lon, y0],
                            [x0 + passo_lon, y0 + passo_lat],
                            [x0, y0 + passo_lat],
                            [x0, y0],
                        ]
                    )
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "zona": int(zona) + 1,
                    "cor": cores.get(int(zona), "#999999"),
                },
                "geometry": {
                    "type": "MultiPolygon",
                    "coordinates": [[c] for c in celulas],
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}
