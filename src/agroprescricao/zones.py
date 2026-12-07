"""Zonagem do talhão a partir do NDVI (k-means em numpy puro).

O talhão é dividido em zonas de vigor (por padrão, 3 zonas). As zonas
são ordenadas pelo NDVI médio, do menor para o maior:

- Zona 1 — baixo vigor (NDVI médio mais baixo) → dose maior.
- Zona 2 — vigor médio → dose de referência.
- Zona 3 — alto vigor (NDVI médio mais alto) → dose menor.

A implementação de k-means é própria e determinística (semente fixa),
para que o projeto não dependa de scikit-learn e o resultado seja
reprodutível: o mesmo talhão sempre gera o mesmo mapa de zonas.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray


def kmeans_1d(
    valores: NDArray[np.float64],
    n_zonas: int = 3,
    max_iter: int = 100,
    seed: int = 42,
) -> tuple[NDArray[np.int64], NDArray[np.float64]]:
    """k-means unidimensional com inicialização por quantis.

    Retorna (rótulos, centroides) com os centroides ordenados em ordem
    crescente, de modo que o rótulo 0 é sempre a zona de menor valor.
    """
    x = np.asarray(valores, dtype=np.float64).ravel()
    x = x[~np.isnan(x)]
    if x.size == 0:
        raise ValueError("Nenhum valor válido para a zonagem.")
    if n_zonas < 1:
        raise ValueError("O número de zonas deve ser >= 1.")
    n_zonas = min(n_zonas, int(np.unique(x).size))
    quantis = np.linspace(0, 1, n_zonas + 2)[1:-1]
    centroides = np.quantile(x, quantis)
    centroides = np.unique(centroides)
    n_zonas = centroides.size
    rotulos = np.zeros(x.size, dtype=np.int64)
    for _ in range(max_iter):
        distancias = np.abs(x[:, None] - centroides[None, :])
        novos_rotulos = np.argmin(distancias, axis=1)
        novos_centroides = np.array(
            [
                x[novos_rotulos == k].mean()
                if np.any(novos_rotulos == k)
                else centroides[k]
                for k in range(n_zonas)
            ]
        )
        if np.array_equal(novos_rotulos, rotulos) and np.allclose(
            novos_centroides, centroides
        ):
            rotulos = novos_rotulos
            centroides = novos_centroides
            break
        rotulos, centroides = novos_rotulos, novos_centroides
    ordem = np.argsort(centroides)
    mapa = {antigo: novo for novo, antigo in enumerate(ordem)}
    rotulos = np.array([mapa[int(r)] for r in rotulos], dtype=np.int64)
    centroides = centroides[ordem]
    return rotulos, centroides


def zonagem(
    ndvi: NDArray[np.float64], n_zonas: int = 3
) -> tuple[NDArray[np.int64], list[dict[str, float | int]]]:
    """Divide um mapa de NDVI em zonas de vigor.

    Retorna a matriz de rótulos (mesmo formato do NDVI, com -1 para
    pixels inválidos/NaN) e o resumo de cada zona: número de pixels,
    área em hectares (pixel Sentinel-2 = 10 m, ou 100 m²) e NDVI médio.
    """
    mapa = np.asarray(ndvi, dtype=np.float64)
    valido = ~np.isnan(mapa)
    rotulos_validos, centroides = kmeans_1d(mapa[valido], n_zonas=n_zonas)
    rotulos = np.full(mapa.shape, -1, dtype=np.int64)
    rotulos[valido] = rotulos_validos
    resumo: list[dict[str, float | int]] = []
    area_pixel_ha = 100.0 / 10_000.0  # pixel de 10 m x 10 m
    for zona in range(len(centroides)):
        mascara = rotulos == zona
        n_pixels = int(np.count_nonzero(mascara))
        resumo.append(
            {
                "zona": zona + 1,
                "pixels": n_pixels,
                "area_ha": round(n_pixels * area_pixel_ha, 4),
                "ndvi_medio": round(float(np.mean(mapa[mascara])), 4),
                "ndvi_min": round(float(np.min(mapa[mascara])), 4),
                "ndvi_max": round(float(np.max(mapa[mascara])), 4),
            }
        )
    return rotulos, resumo
