"""Testes da prescrição e do relatório de economia."""

import numpy as np
import pytest

from agroprescricao.economy import calcular_economia
from agroprescricao.prescription import Prescricao, mapa_doses


def _prescricao_exemplo() -> Prescricao:
    zonas = [
        {"zona": 1, "area_ha": 5.0, "ndvi_medio": 0.30},
        {"zona": 2, "area_ha": 10.0, "ndvi_medio": 0.55},
        {"zona": 3, "area_ha": 5.0, "ndvi_medio": 0.80},
    ]
    return Prescricao(
        dose_referencia_l_ha=100.0,
        fatores_por_zona={1: 1.25, 2: 1.0, 3: 0.7},
        preco_litro=2.50,
        zonas=zonas,
    )


def test_dose_por_zona():
    p = _prescricao_exemplo()
    assert p.dose_zona(1) == pytest.approx(125.0)
    assert p.dose_zona(2) == pytest.approx(100.0)
    assert p.dose_zona(3) == pytest.approx(70.0)


def test_volume_total():
    p = _prescricao_exemplo()
    # 5*125 + 10*100 + 5*70 = 625 + 1000 + 350 = 1975 L
    assert p.volume_total_litros() == pytest.approx(1975.0)


def test_custo_total():
    p = _prescricao_exemplo()
    assert p.custo_total() == pytest.approx(1975.0 * 2.50)


def test_tabela_prescricao():
    p = _prescricao_exemplo()
    tabela = p.tabela()
    assert len(tabela) == 3
    assert tabela[0]["volume_litros"] == pytest.approx(625.0)
    assert tabela[2]["volume_litros"] == pytest.approx(350.0)


def test_mapa_doses():
    rotulos = np.array([[0, 0, 1], [2, 2, 1]])
    p = _prescricao_exemplo()
    doses = mapa_doses(rotulos, p)
    assert doses[0, 0] == pytest.approx(125.0)
    assert doses[0, 2] == pytest.approx(100.0)
    assert doses[1, 0] == pytest.approx(70.0)


def test_economia():
    p = _prescricao_exemplo()
    relatorio = calcular_economia(p, area_total_ha=20.0)
    # Uniforme: 20 ha * 100 L/ha = 2000 L. Variável: 1975 L.
    assert relatorio.volume_uniforme_litros == pytest.approx(2000.0)
    assert relatorio.volume_variavel_litros == pytest.approx(1975.0)
    assert relatorio.economia_litros == pytest.approx(25.0)
    assert relatorio.economia_reais == pytest.approx(62.50)
    # round(1.25, 1) == 1.2 no arredondamento bancário do Python.
    assert relatorio.economia_percentual == pytest.approx(1.2)
    assert "Economia" in relatorio.para_markdown()


def test_economia_pode_ser_negativa_e_mostra_isso():
    # Se as zonas de baixo vigor dominarem, a taxa variável gasta mais.
    p = Prescricao(
        dose_referencia_l_ha=100.0,
        fatores_por_zona={1: 1.25, 2: 1.0, 3: 0.7},
        preco_litro=2.50,
        zonas=[{"zona": 1, "area_ha": 18.0, "ndvi_medio": 0.3}],
    )
    relatorio = calcular_economia(p, area_total_ha=18.0)
    assert relatorio.economia_litros < 0
