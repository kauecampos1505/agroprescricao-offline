"""Testes da zonagem (k-means) do talhão."""

import numpy as np
import pytest

from agroprescricao.zones import kmeans_1d, zonagem


def test_kmeans_separa_tres_grupos():
    valores = np.array([0.1, 0.12, 0.11, 0.5, 0.52, 0.49, 0.85, 0.88, 0.83])
    rotulos, centroides = kmeans_1d(valores, n_zonas=3)
    assert len(set(rotulos.tolist())) == 3
    assert centroides[0] < centroides[1] < centroides[2]
    # O menor valor fica na zona 0 e o maior na zona 2.
    assert rotulos[0] == 0
    assert rotulos[-1] == 2


def test_kmeans_deterministico():
    rng = np.random.default_rng(7)
    valores = rng.random(200)
    r1, c1 = kmeans_1d(valores, n_zonas=3)
    r2, c2 = kmeans_1d(valores, n_zonas=3)
    assert np.array_equal(r1, r2)
    assert np.allclose(c1, c2)


def test_zonagem_area_e_resumo():
    ndvi = np.array(
        [
            [0.1, 0.1, 0.8, 0.8],
            [0.1, 0.1, 0.8, 0.8],
            [0.45, 0.45, 0.45, 0.45],
            [0.45, 0.45, 0.45, 0.45],
        ]
    )
    rotulos, resumo = zonagem(ndvi, n_zonas=3)
    assert rotulos.shape == ndvi.shape
    assert len(resumo) == 3
    area_total = sum(z["area_ha"] for z in resumo)
    # 16 pixels de 10 m x 10 m = 0,16 ha.
    assert area_total == pytest.approx(0.16)
    ndvis_medios = [z["ndvi_medio"] for z in resumo]
    assert ndvis_medios == sorted(ndvis_medios)
    assert resumo[0]["ndvi_medio"] == pytest.approx(0.1)
    assert resumo[2]["ndvi_medio"] == pytest.approx(0.8)


def test_zonagem_rejeita_vazio():
    with pytest.raises(ValueError):
        kmeans_1d(np.array([np.nan, np.nan]), n_zonas=3)
