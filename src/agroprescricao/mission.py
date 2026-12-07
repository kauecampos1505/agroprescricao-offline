"""Plano de missão de pulverização para drone.

Gera um padrão de voo vai-e-vem (boustrophedon) cobrindo o polígono
do talhão, com faixas paralelas espaçadas pela largura de trabalho
do pulverizador, e exporta em dois formatos:

- MAVLink ``.waypoints`` (formato QGC WPL 110), lido por ArduPilot /
  Mission Planner / QGroundControl.
- CSV de waypoints no formato documentado em ``docs/formatos.md``,
  compatível com a importação de missão de aplicativos DJI
  (DJI SmartFarm / DJI Pilot) após a conversão indicada na
  documentação.

Os waypoints são gerados a partir do polígono do talhão (GeoJSON) e
da largura de faixa. A altitude, a velocidade e a altura de retorno
são parâmetros do usuário.
"""

from __future__ import annotations

import csv
import io
import math
from dataclasses import dataclass


METROS_POR_GRAU_LAT = 111_320.0


def _metros_por_grau_lon(latitude: float) -> float:
    return METROS_POR_GRAU_LAT * math.cos(math.radians(latitude))


def ponto_em_poligono(
    lon: float, lat: float, poligono: list[tuple[float, float]]
) -> bool:
    """Teste ponto-em-polígono (ray casting). Polígono = [(lon, lat), ...]."""
    dentro = False
    n = len(poligono)
    j = n - 1
    for i in range(n):
        xi, yi = poligono[i]
        xj, yj = poligono[j]
        if (yi > lat) != (yj > lat):
            x_intersecao = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < x_intersecao:
                dentro = not dentro
        j = i
    return dentro


def _intersecao_segmento_linha(
    p1: tuple[float, float], p2: tuple[float, float], linha_lat: float
) -> float | None:
    """Longitude da interseção do segmento p1-p2 com a latitude dada."""
    (x1, y1), (x2, y2) = p1, p2
    if y1 == y2:
        return None
    if (linha_lat < min(y1, y2)) or (linha_lat > max(y1, y2)):
        return None
    return x1 + (x2 - x1) * (linha_lat - y1) / (y2 - y1)


@dataclass
class Waypoint:
    """Um ponto do plano de voo."""

    latitude: float
    longitude: float
    altitude_m: float
    velocidade_ms: float = 5.0


def gerar_rota(
    poligono: list[tuple[float, float]],
    largura_faixa_m: float = 5.0,
    altitude_m: float = 3.0,
    velocidade_ms: float = 5.0,
) -> list[Waypoint]:
    """Gera a rota vai-e-vem cobrindo o polígono do talhão.

    As faixas são linhas de latitude constante, espaçadas pela largura
    de faixa, percorridas em sentidos alternados. Os pontos extremos de
    cada faixa são as interseções com a borda do polígono.
    """
    if len(poligono) < 3:
        raise ValueError("O polígono do talhão precisa de ao menos 3 vértices.")
    if largura_faixa_m <= 0:
        raise ValueError("A largura de faixa deve ser maior que zero.")
    lats = [p[1] for p in poligono]
    lat_min, lat_max = min(lats), max(lats)
    passo_graus = largura_faixa_m / METROS_POR_GRAU_LAT
    waypoints: list[Waypoint] = []
    faixa = 0
    lat = lat_min + passo_graus / 2.0
    while lat <= lat_max:
        intersecoes: list[float] = []
        n = len(poligono)
        for i in range(n):
            lon = _intersecao_segmento_linha(poligono[i], poligono[(i + 1) % n], lat)
            if lon is not None:
                intersecoes.append(lon)
        intersecoes = sorted(set(round(v, 9) for v in intersecoes))
        if len(intersecoes) >= 2:
            lon_inicio, lon_fim = intersecoes[0], intersecoes[-1]
            # Recua 0,5 m de cada extremidade para que os waypoints
            # fiquem estritamente dentro do talhão (e a pulverização
            # não comece fora da borda).
            recuo_graus = 0.5 / _metros_por_grau_lon(lat)
            if lon_fim - lon_inicio > 2 * recuo_graus:
                lon_inicio += recuo_graus
                lon_fim -= recuo_graus
            if faixa % 2 == 1:
                lon_inicio, lon_fim = lon_fim, lon_inicio
            waypoints.append(Waypoint(lat, lon_inicio, altitude_m, velocidade_ms))
            waypoints.append(Waypoint(lat, lon_fim, altitude_m, velocidade_ms))
        faixa += 1
        lat += passo_graus
    if not waypoints:
        raise ValueError("Não foi possível gerar a rota para este polígono.")
    return waypoints


def distancia_total_m(waypoints: list[Waypoint]) -> float:
    """Distância total da rota, em metros (aproximação equiretangular)."""
    total = 0.0
    for a, b in zip(waypoints, waypoints[1:]):
        dlat = (b.latitude - a.latitude) * METROS_POR_GRAU_LAT
        dlon = (b.longitude - a.longitude) * _metros_por_grau_lon(a.latitude)
        total += math.hypot(dlat, dlon)
    return round(total, 1)


def tempo_estimado_min(waypoints: list[Waypoint]) -> float:
    """Tempo estimado de voo em minutos (sem contar decolagem/pouso)."""
    if len(waypoints) < 2:
        return 0.0
    velocidade = waypoints[0].velocidade_ms or 5.0
    return round(distancia_total_m(waypoints) / velocidade / 60.0, 1)


def exportar_mavlink(waypoints: list[Waypoint], home: Waypoint | None = None) -> str:
    """Exporta a rota no formato MAVLink ``.waypoints`` (QGC WPL 110).

    Colunas: seq, current, frame, command, param1..4, lat, lon, alt,
    autocontinue. Frame 3 = GLOBAL_RELATIVE_ALT. Comandos usados:
    16 = NAV_WAYPOINT, 22 = NAV_TAKEOFF, 21 = NAV_LAND.
    """
    inicio = home or waypoints[0]
    linhas = ["QGC WPL 110"]
    linhas.append(
        f"0\t1\t3\t16\t0\t0\t0\t0\t{inicio.latitude:.7f}\t{inicio.longitude:.7f}\t{inicio.altitude_m:.1f}\t1"
    )
    linhas.append(
        f"1\t0\t3\t22\t0\t0\t0\t0\t{inicio.latitude:.7f}\t{inicio.longitude:.7f}\t{inicio.altitude_m:.1f}\t1"
    )
    for i, wp in enumerate(waypoints, start=2):
        linhas.append(
            f"{i}\t0\t3\t16\t0\t0\t0\t0\t{wp.latitude:.7f}\t{wp.longitude:.7f}\t{wp.altitude_m:.1f}\t1"
        )
    seq = len(waypoints) + 2
    ultimo = waypoints[-1]
    linhas.append(
        f"{seq}\t0\t3\t21\t0\t0\t0\t0\t{ultimo.latitude:.7f}\t{ultimo.longitude:.7f}\t0.0\t1"
    )
    return "\n".join(linhas) + "\n"


def exportar_dji_csv(waypoints: list[Waypoint]) -> str:
    """Exporta a rota como CSV de waypoints (ver docs/formatos.md).

    Colunas: latitude, longitude, altitude_m, velocidade_ms, acao.
    A ação ``pulverizar`` marca os trechos de aplicação; ``transito``
    marca deslocamentos sem aplicação.
    """
    buffer = io.StringIO()
    escritor = csv.writer(buffer, lineterminator="\n")
    escritor.writerow(["latitude", "longitude", "altitude_m", "velocidade_ms", "acao"])
    for i, wp in enumerate(waypoints):
        acao = "pulverizar" if i % 2 == 1 else "transito"
        escritor.writerow(
            [
                f"{wp.latitude:.7f}",
                f"{wp.longitude:.7f}",
                f"{wp.altitude_m:.1f}",
                f"{wp.velocidade_ms:.1f}",
                acao,
            ]
        )
    return buffer.getvalue()


def resumo_missao(waypoints: list[Waypoint]) -> dict:
    """Resumo da missão para exibição e relatório.

    ``voos_estimados`` assume 25 minutos de autonomia por bateria —
    uma missão longa precisa ser dividida em vários voos, com troca
    de bateria entre eles.
    """
    tempo = tempo_estimado_min(waypoints)
    return {
        "waypoints": len(waypoints),
        "distancia_m": distancia_total_m(waypoints),
        "tempo_estimado_min": tempo,
        "voos_estimados": max(1, math.ceil(tempo / 25.0)),
    }
