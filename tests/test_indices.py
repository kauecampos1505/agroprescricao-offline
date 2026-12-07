"""Testes dos índices de vegetação (NDVI e NDRE)."""

import numpy as np
import pytest

from agroprescricao.indices import estatisticas, ndre, ndvi


def test_ndvi_valor_conhecido():
    nir = np.array([[0.5, 0.3]])
    vermelho = np.array([[0.1, 0.3]])
    resultado = ndvi(nir, vermelho)
    assert resultado[0, 0] == pytest.approx((0.5 - 0.1) / (0.5 + 0.1))
    assert resultado[0, 1] == pytest.approx(0.0)


def test_ndvi_intervalo():
    rng = np.random.default_rng(0)
    nir = rng.random((10, 10))
    vermelho = rng.random((10, 10))
    resultado = ndvi(nir, vermelho)
    assert np.all(resultado >= -1.0)
    assert np.all(resultado <= 1.0)


def test_ndvi_divisao_por_zero():
    resultado = ndvi(np.array([[0.0]]), np.array([[0.0]]))
    assert resultado[0, 0] == 0.0


def test_ndre_menor_que_ndvi_em_dossel_fechado():
    nir = np.array([[0.6]])
    vermelho = np.array([[0.05]])
    red_edge = np.array([[0.25]])
    assert ndre(nir, red_edge)[0, 0] < ndvi(nir, vermelho)[0, 0]


def test_estatisticas():
    indice = np.array([[0.2, 0.6], [np.nan, 0.4]])
    stats = estatisticas(indice)
    assert stats["min"] == pytest.approx(0.2)
    assert stats["max"] == pytest.approx(0.6)
    assert stats["media"] == pytest.approx(0.4)
    assert stats["mediana"] == pytest.approx(0.4)
