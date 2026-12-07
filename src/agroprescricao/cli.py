"""Interface de linha de comando do AgroPrescrição Offline.

Comandos:

- ``agroprescricao demo`` — roda o pipeline completo no talhão de
  demonstração (sem conta Copernicus, sem drone) e gera os arquivos
  de saída.
- ``agroprescricao sentinel fetch`` — busca e baixa cenas Sentinel-2
  do Copernicus Data Space (conta gratuita).
- ``agroprescricao ndvi`` — calcula NDVI/NDRE a partir de bandas
  ``.npy``.
- ``agroprescricao zonas`` — divide um NDVI em zonas de vigor.
- ``agroprescricao missao`` — gera o plano de voo a partir de um
  polígono GeoJSON.
- ``agroprescricao serve`` — inicia o web app local.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from agroprescricao import __version__, indices, mission
from agroprescricao.demo import campo_demo, geojson_demo
from agroprescricao.economy import calcular_economia
from agroprescricao.pipeline import analisar_campo
from agroprescricao.prescription import Prescricao
from agroprescricao.zones import zonagem


def _saida_publica(analise: dict) -> dict:
    """Remove as chaves internas (não serializáveis) da análise."""
    return {k: v for k, v in analise.items() if not k.startswith("_")}


def cmd_demo(args: argparse.Namespace) -> int:
    """Pipeline completo no talhão de demonstração."""
    campo = campo_demo()
    analise = analisar_campo(
        campo,
        dose_referencia_l_ha=args.dose,
        preco_litro=args.preco,
        largura_faixa_m=args.faixa,
        altitude_m=args.altitude,
        velocidade_ms=args.velocidade,
    )
    saida = Path(args.out)
    saida.mkdir(parents=True, exist_ok=True)
    rota = analise["_rota"]
    (saida / "prescricao.json").write_text(
        json.dumps(_saida_publica(analise), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (saida / "missao.waypoints").write_text(
        mission.exportar_mavlink(rota), encoding="utf-8"
    )
    (saida / "missao_dji.csv").write_text(
        mission.exportar_dji_csv(rota), encoding="utf-8"
    )
    (saida / "talhao.geojson").write_text(
        json.dumps(geojson_demo(), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    np.savez_compressed(
        saida / "ndvi.npz",
        ndvi=analise["_ndvi"],
        rotulos=analise["_rotulos"],
    )
    economia = calcular_economia(
        Prescricao(
            dose_referencia_l_ha=args.dose,
            preco_litro=args.preco,
            zonas=analise["zonas"],
        ),
        analise["campo"]["area_ha"],
    )
    (saida / "relatorio-economia.md").write_text(
        economia.para_markdown(), encoding="utf-8"
    )
    print(f"Talhão de demonstração: {analise['campo']['area_ha']:.2f} ha")
    print(f"NDVI médio: {analise['ndvi']['media']:.3f}")
    for zona in analise["zonas"]:
        print(
            f"Zona {zona['zona']}: {zona['area_ha']:.2f} ha, "
            f"NDVI médio {zona['ndvi_medio']:.3f}"
        )
    print(
        f"Missão: {analise['missao']['waypoints']} waypoints, "
        f"{analise['missao']['distancia_m']:.0f} m, "
        f"~{analise['missao']['tempo_estimado_min']:.1f} min"
    )
    print(
        f"Economia: {economia.economia_litros:.1f} L "
        f"(R$ {economia.economia_reais:.2f}, {economia.economia_percentual:.1f}%)"
    )
    print(f"Arquivos gerados em: {saida.resolve()}")
    return 0


def cmd_sentinel_fetch(args: argparse.Namespace) -> int:
    """Busca e baixa cenas Sentinel-2 do Copernicus."""
    from agroprescricao import sentinel

    token = sentinel.obter_token()
    geojson = json.loads(Path(args.geojson).read_text(encoding="utf-8"))
    coords = geojson["geometry"]["coordinates"][0]
    wkt = "POLYGON((" + ", ".join(f"{c[0]} {c[1]}" for c in coords) + "))"
    produtos = sentinel.buscar_produtos(
        token, wkt, args.inicio, args.fim, nuvens_max=args.nuvens
    )
    if not produtos:
        print("Nenhuma cena encontrada para o período e o polígono informados.")
        return 1
    for produto in produtos:
        print(f"Encontrado: {produto}")
    escolhido = produtos[0]
    print(f"Baixando: {escolhido.nome}")
    caminho = sentinel.baixar_produto(token, escolhido, Path(args.out))
    print(f"Produto salvo em: {caminho}")
    try:
        bandas = sentinel.bandas_para_npy(caminho, Path(args.out) / "bandas")
        for banda, caminho_banda in bandas.items():
            print(f"Banda {banda}: {caminho_banda}")
    except RuntimeError as erro:
        print(str(erro))
    return 0


def cmd_ndvi(args: argparse.Namespace) -> int:
    """Calcula NDVI/NDRE a partir de bandas .npy."""
    nir = np.load(args.nir)
    vermelho = np.load(args.vermelho)
    resultado = indices.ndvi(nir, vermelho)
    if args.red_edge:
        red_edge = np.load(args.red_edge)
        ndre = indices.ndre(nir, red_edge)
        np.savez_compressed(args.out, ndvi=resultado, ndre=ndre)
    else:
        np.savez_compressed(args.out, ndvi=resultado)
    print(f"NDVI calculado: média {float(np.mean(resultado)):.3f} → {args.out}")
    return 0


def cmd_zonas(args: argparse.Namespace) -> int:
    """Divide um NDVI (.npz com chave 'ndvi') em zonas de vigor."""
    dados = np.load(args.ndvi)
    rotulos, resumo = zonagem(dados["ndvi"], n_zonas=args.zonas)
    print(json.dumps(resumo, indent=2, ensure_ascii=False))
    if args.out:
        np.save(args.out, rotulos)
        print(f"Rótulos salvos em: {args.out}")
    return 0


def cmd_missao(args: argparse.Namespace) -> int:
    """Gera o plano de voo a partir de um polígono GeoJSON."""
    geojson = json.loads(Path(args.geojson).read_text(encoding="utf-8"))
    poligono = [tuple(c) for c in geojson["geometry"]["coordinates"][0]]
    rota = mission.gerar_rota(
        poligono,
        largura_faixa_m=args.faixa,
        altitude_m=args.altitude,
        velocidade_ms=args.velocidade,
    )
    resumo = mission.resumo_missao(rota)
    print(
        f"{len(rota)} waypoints, {resumo['distancia_m']:.0f} m, "
        f"~{resumo['tempo_estimado_min']:.1f} min"
    )
    Path(args.out).write_text(mission.exportar_mavlink(rota), encoding="utf-8")
    dji = Path(args.out).with_suffix(".csv")
    dji.write_text(mission.exportar_dji_csv(rota), encoding="utf-8")
    print(f"MAVLink: {args.out}")
    print(f"DJI CSV: {dji}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    """Inicia o web app local."""
    import uvicorn

    print(f"AgroPrescrição Offline — web app em http://{args.host}:{args.port}")
    uvicorn.run(
        "agroprescricao.web:app",
        host=args.host,
        port=args.port,
        reload=False,
    )
    return 0


def construir_parser() -> argparse.ArgumentParser:
    """Constrói o parser da CLI."""
    parser = argparse.ArgumentParser(
        prog="agroprescricao",
        description="Prescrição de pulverização a taxa variável — offline, em pt-BR.",
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    sub = parser.add_subparsers(dest="comando", required=True)

    p_demo = sub.add_parser("demo", help="Pipeline completo no talhão de demonstração.")
    p_demo.add_argument(
        "--dose", type=float, default=100.0, help="Dose de referência (L/ha)."
    )
    p_demo.add_argument(
        "--preco", type=float, default=2.50, help="Preço da calda (R$/L)."
    )
    p_demo.add_argument(
        "--faixa", type=float, default=5.0, help="Largura de faixa (m)."
    )
    p_demo.add_argument(
        "--altitude", type=float, default=3.0, help="Altitude de voo (m)."
    )
    p_demo.add_argument(
        "--velocidade", type=float, default=5.0, help="Velocidade (m/s)."
    )
    p_demo.add_argument("--out", default="saida-demo", help="Diretório de saída.")
    p_demo.set_defaults(funcao=cmd_demo)

    p_fetch = sub.add_parser("sentinel", help="Sentinel-2 via Copernicus Data Space.")
    sub_fetch = p_fetch.add_subparsers(dest="subcomando", required=True)
    p_f = sub_fetch.add_parser("fetch", help="Buscar e baixar cenas Sentinel-2.")
    p_f.add_argument("--geojson", required=True, help="Polígono do talhão (GeoJSON).")
    p_f.add_argument("--inicio", required=True, help="Data inicial (AAAA-MM-DD).")
    p_f.add_argument("--fim", required=True, help="Data final (AAAA-MM-DD).")
    p_f.add_argument(
        "--nuvens", type=float, default=20.0, help="Cobertura máxima de nuvens (%)."
    )
    p_f.add_argument("--out", default="data", help="Diretório de download.")
    p_f.set_defaults(funcao=cmd_sentinel_fetch)

    p_ndvi = sub.add_parser("ndvi", help="Calcular NDVI/NDRE a partir de bandas .npy.")
    p_ndvi.add_argument("--nir", required=True, help="Banda NIR (B08) em .npy.")
    p_ndvi.add_argument(
        "--vermelho", required=True, help="Banda vermelha (B04) em .npy."
    )
    p_ndvi.add_argument("--red-edge", help="Banda red edge (B05) em .npy.")
    p_ndvi.add_argument("--out", required=True, help="Arquivo .npz de saída.")
    p_ndvi.set_defaults(funcao=cmd_ndvi)

    p_zonas = sub.add_parser("zonas", help="Dividir um NDVI em zonas de vigor.")
    p_zonas.add_argument(
        "--ndvi", required=True, help="Arquivo .npz com a chave 'ndvi'."
    )
    p_zonas.add_argument("--zonas", type=int, default=3, help="Número de zonas.")
    p_zonas.add_argument("--out", help="Arquivo .npy de saída com os rótulos.")
    p_zonas.set_defaults(funcao=cmd_zonas)

    p_missao = sub.add_parser("missao", help="Gerar o plano de voo do drone.")
    p_missao.add_argument(
        "--geojson", required=True, help="Polígono do talhão (GeoJSON)."
    )
    p_missao.add_argument(
        "--faixa", type=float, default=5.0, help="Largura de faixa (m)."
    )
    p_missao.add_argument(
        "--altitude", type=float, default=3.0, help="Altitude de voo (m)."
    )
    p_missao.add_argument(
        "--velocidade", type=float, default=5.0, help="Velocidade (m/s)."
    )
    p_missao.add_argument(
        "--out", default="missao.waypoints", help="Arquivo .waypoints de saída."
    )
    p_missao.set_defaults(funcao=cmd_missao)

    p_serve = sub.add_parser("serve", help="Iniciar o web app local.")
    p_serve.add_argument(
        "--host", default="127.0.0.1", help="Host (padrão: 127.0.0.1)."
    )
    p_serve.add_argument("--port", type=int, default=8000, help="Porta (padrão: 8000).")
    p_serve.set_defaults(funcao=cmd_serve)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada da CLI."""
    parser = construir_parser()
    args = parser.parse_args(argv)
    return int(args.funcao(args))


if __name__ == "__main__":
    sys.exit(main())
