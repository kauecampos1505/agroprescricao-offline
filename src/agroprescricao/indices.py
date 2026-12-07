"""Índices de vegetação (NDVI e NDRE) a partir de bandas espectrais.

As bandas do Sentinel-2 usadas aqui são:

- B04 (vermelho, 665 nm, 10 m/px)
- B05 (red edge, 705 nm, 20 m/px, reamostrada para 10 m)
- B08 (infravermelho próximo, 842 nm, 10 m/px)

Fórmulas:

- NDVI = (NIR - Vermelho) / (NIR + Vermelho)
- NDRE = (NIR - RedEdge) / (NIR + RedEdge)

Os valores ficam no intervalo [-1, 1]. Vegetação sadia e densa tem
NDVI alto (0,6 a 0,9); solo exposto fica perto de 0; água e nuvens
ficam negativos.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


def _indice(a: NDArray[np.float64], b: NDArray[np.float64]) -> NDArray[np.float64]:
    """Calcula (a - b) / (a + b) com proteção contra divisão por zero."""
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    denominador = a + b
    with np.errstate(divide="ignore", invalid="ignore"):
        resultado = np.where(denominador == 0, 0.0, (a - b) / denominador)
    return np.clip(resultado, -1.0, 1.0)


def ndvi(
    nir: NDArray[np.float64], vermelho: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Índice de Vegetação por Diferença Normalizada (NDVI).

    Parâmetros
    ----------
    nir: reflectância do infravermelho próximo (banda B08).
    vermelho: reflectância do vermelho (banda B04).
    """
    return _indice(nir, vermelho)


def ndre(
    nir: NDArray[np.float64], red_edge: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Índice de Vegetação por Diferença Normalizada de Red Edge (NDRE).

    O NDRE é mais sensível que o NDVI em lavouras com dossel fechado,
    onde o NDVI satura. Útil para acompanhar o vigor em estádios
    avançados da cultura.
    """
    return _indice(nir, red_edge)


def estatisticas(indice: NDArray[np.float64]) -> dict[str, float]:
    """Estatísticas descritivas de um índice, ignorando NaN."""
    valores = np.asarray(indice, dtype=np.float64)
    validos = valores[~np.isnan(valores)]
    if validos.size == 0:
        return {
            "min": 0.0,
            "max": 0.0,
            "media": 0.0,
            "mediana": 0.0,
            "desvio_padrao": 0.0,
        }
    return {
        "min": float(np.min(validos)),
        "max": float(np.max(validos)),
        "media": float(np.mean(validos)),
        "mediana": float(np.median(validos)),
        "desvio_padrao": float(np.std(validos)),
    }
