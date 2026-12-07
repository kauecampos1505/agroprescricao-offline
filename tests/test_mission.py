"""Testes do plano de missão (rota, MAVLink e DJI CSV)."""

import pytest

from agroprescricao.mission import (
    distancia_total_m,
    exportar_dji_csv,
    exportar_mavlink,
    gerar_rota,
    ponto_em_poligono,
    resumo_missao,
)

POLIGONO = [
    (-38.96800, -12.25800),
    (-38.96350, -12.25800),
    (-38.96350, -12.25350),
    (-38.96800, -12.25350),
]


def test_ponto_em_poligono():
    assert ponto_em_poligono(-38.96575, -12.25575, POLIGONO)
    assert not ponto_em_poligono(-38.97000, -12.25575, POLIGONO)
    assert not ponto_em_poligono(-38.96575, -12.25000, POLIGONO)


def test_gerar_rota_cobre_o_talhao():
    rota = gerar_rota(POLIGONO, largura_faixa_m=5.0)
    # ~500 m de altura / 5 m por faixa = ~100 faixas x 2 pontos.
    assert 150 < len(rota) <= 220
    for wp in rota:
        assert ponto_em_poligono(wp.longitude, wp.latitude, POLIGONO)
    assert distancia_total_m(rota) > 0


def test_rota_alterna_o_sentido():
    rota = gerar_rota(POLIGONO, largura_faixa_m=50.0)
    lons_primeira = (rota[0].longitude, rota[1].longitude)
    lons_segunda = (rota[2].longitude, rota[3].longitude)
    assert (lons_primeira[0] < lons_primeira[1]) != (lons_segunda[0] < lons_segunda[1])


def test_gerar_rota_rejeita_poligono_invalido():
    with pytest.raises(ValueError):
        gerar_rota([(-38.96, -12.25), (-38.95, -12.25)], largura_faixa_m=5.0)


def test_exportar_mavlink():
    rota = gerar_rota(POLIGONO, largura_faixa_m=50.0)
    texto = exportar_mavlink(rota)
    linhas = texto.strip().split("\n")
    assert linhas[0] == "QGC WPL 110"
    # cabeçalho + home + decolagem + waypoints + pouso
    assert len(linhas) == len(rota) + 4
    campos = linhas[3].split("\t")
    assert len(campos) == 12
    assert campos[3] == "16"  # NAV_WAYPOINT
    assert campos[2] == "3"  # GLOBAL_RELATIVE_ALT
    assert linhas[1].split("\t")[3] == "16"  # home (NAV_WAYPOINT)
    assert linhas[2].split("\t")[3] == "22"  # NAV_TAKEOFF
    assert linhas[-1].split("\t")[3] == "21"  # NAV_LAND


def test_exportar_dji_csv():
    rota = gerar_rota(POLIGONO, largura_faixa_m=50.0)
    texto = exportar_dji_csv(rota)
    linhas = texto.strip().split("\n")
    assert linhas[0] == "latitude,longitude,altitude_m,velocidade_ms,acao"
    assert len(linhas) == len(rota) + 1
    assert "pulverizar" in texto


def test_resumo_missao():
    rota = gerar_rota(POLIGONO, largura_faixa_m=50.0)
    resumo = resumo_missao(rota)
    assert resumo["waypoints"] == len(rota)
    assert resumo["distancia_m"] > 0
    assert resumo["tempo_estimado_min"] > 0
    # Missão longa exige mais de um voo (25 min por bateria).
    rota_longa = gerar_rota(POLIGONO, largura_faixa_m=5.0)
    assert resumo_missao(rota_longa)["voos_estimados"] > 1
