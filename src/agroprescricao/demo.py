"""Talhão de demonstração: dados sintéticos e determinísticos.

O modo de demonstração existe para que qualquer pessoa rode o
projeto completo — NDVI, zonas, prescrição, missão e economia — sem
conta no Copernicus, sem drone e sem internet.

O talhão sintético fica em Feira de Santana (BA), tem cerca de 24,5 ha
e apresenta três regiões de vigor bem definidas (uma mancha de baixo
vigor, uma faixa intermediária e o restante com alto vigor), de modo
que as 3 zonas aparecem claramente no mapa.

Os valores são sintéticos e servem apenas para demonstrar o fluxo.
Não representam uma lavoura real nem devem ser usados como base
para decisões agronômicas.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

# Talhão de demonstração: retângulo de ~490 m x 500 m (~24,5 ha)
# em Feira de Santana, Bahia. A grade de 49 x 50 pixels de 10 m
# cobre o polígono com fidelidade (1 pixel = 100 m²).
POLIGONO_DEMO: list[tuple[float, float]] = [
    (-38.96800, -12.25800),
    (-38.96350, -12.25800),
    (-38.96350, -12.25350),
    (-38.96800, -12.25350),
]

RESOLUCAO_M = 10.0
SEED = 42


@dataclass
class CampoDemo:
    """Bandas sintéticas e metadados do talhão de demonstração."""

    poligono: list[tuple[float, float]]
    vermelho: NDArray[np.float64]
    nir: NDArray[np.float64]
    red_edge: NDArray[np.float64]
    resolucao_m: float = RESOLUCAO_M
    origem: str = "sintético (demonstração)"

    @property
    def linhas(self) -> int:
        return self.vermelho.shape[0]

    @property
    def colunas(self) -> int:
        return self.vermelho.shape[1]

    @property
    def area_ha(self) -> float:
        return round(self.linhas * self.colunas * self.resolucao_m**2 / 10_000.0, 2)


def gerar_campo_demo(
    linhas: int = 50, colunas: int = 49, seed: int = SEED
) -> CampoDemo:
    """Gera as bandas sintéticas do talhão de demonstração.

    O padrão espacial combina um gradiente suave, uma mancha de baixo
    vigor no canto sudoeste e ruído, com semente fixa para que o
    resultado seja sempre o mesmo.
    """
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:linhas, 0:colunas]
    gradiente = 0.25 + 0.55 * (xx / colunas) + 0.15 * (yy / linhas)
    # Mancha de baixo vigor no canto sudoeste.
    mancha = np.exp(
        -(((xx - 8.0) ** 2) / (2 * 6.0**2) + ((yy - 40.0) ** 2) / (2 * 8.0**2))
    )
    vigor = np.clip(gradiente - 0.45 * mancha, 0.05, 0.95)
    vigor += rng.normal(0, 0.03, size=vigor.shape)
    vigor = np.clip(vigor, 0.05, 0.95)
    # Reflectâncias coerentes com o vigor: NIR sobe e vermelho cai
    # quando a vegetação está sadia.
    nir = 0.18 + 0.45 * vigor + rng.normal(0, 0.01, size=vigor.shape)
    vermelho = 0.16 - 0.10 * vigor + rng.normal(0, 0.005, size=vigor.shape)
    red_edge = 0.20 + 0.30 * vigor + rng.normal(0, 0.01, size=vigor.shape)
    return CampoDemo(
        poligono=list(POLIGONO_DEMO),
        vermelho=np.clip(vermelho, 0.01, 1.0),
        nir=np.clip(nir, 0.01, 1.0),
        red_edge=np.clip(red_edge, 0.01, 1.0),
    )


def campo_demo() -> CampoDemo:
    """Atalho para o talhão de demonstração padrão."""
    return gerar_campo_demo()


def geojson_demo() -> dict:
    """GeoJSON do polígono do talhão de demonstração."""
    return {
        "type": "Feature",
        "properties": {"nome": "Talhão Demonstração — Feira de Santana/BA"},
        "geometry": {
            "type": "Polygon",
            "coordinates": [
                [list(p) for p in POLIGONO_DEMO] + [list(POLIGONO_DEMO[0])]
            ],
        },
    }
