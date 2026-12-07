"""Web app local do AgroPrescrição Offline (FastAPI).

Rotas:

- ``GET /`` — interface web (mapa, zonas, doses, economia).
- ``GET /api/demo`` — análise completa do talhão de demonstração.
- ``GET /api/demo/zonas`` — zonas do talhão de demonstração (GeoJSON).
- ``GET /api/demo/missao?formato=mavlink|dji`` — plano de voo.
- ``POST /api/analisar`` — análise de um polígono desenhado no mapa
  (modo simulação, com NDVI sintético determinístico — ver
  ``agroprescricao.demo``).

O app roda 100% local (``agroprescricao serve``). Os tiles do mapa
(OpenStreetMap) exigem internet; sem ela, a tabela de doses, o
relatório de economia e os downloads continuam funcionando, e o mapa
mostra as zonas sobre um fundo vazio.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from agroprescricao import __version__, mission
from agroprescricao.demo import CampoDemo, gerar_campo_demo
from agroprescricao.pipeline import analisar_campo, zonas_geojson

DIRETORIO_STATIC = Path(__file__).resolve().parent.parent.parent / "web" / "static"

app = FastAPI(
    title="AgroPrescrição Offline",
    description=(
        "Prescrição de pulverização a taxa variável a partir de "
        "imagens gratuitas do satélite Sentinel-2. Offline, em pt-BR."
    ),
    version=__version__,
)


class ParametrosAnalise(BaseModel):
    """Parâmetros da análise enviados pela interface web."""

    poligono: list[list[float]] = Field(
        description="Vértices do talhão como [longitude, latitude]."
    )
    dose_referencia_l_ha: float = Field(default=100.0, gt=0)
    preco_litro: float = Field(default=2.50, ge=0)
    fatores_por_zona: dict[int, float] | None = Field(default=None)
    largura_faixa_m: float = Field(default=5.0, gt=0)
    altitude_m: float = Field(default=3.0, gt=0)
    velocidade_ms: float = Field(default=5.0, gt=0)
    n_zonas: int = Field(default=3, ge=2, le=5)


def _campo_de_poligono(poligono: list[list[float]]) -> CampoDemo:
    """Gera um campo sintético determinístico para um polígono qualquer.

    Modo simulação: o NDVI é gerado a partir da posição dos pixels,
    com semente derivada do polígono, para que o mesmo desenho sempre
    produza o mesmo mapa. Para dados reais de satélite, use a CLI
    (``agroprescricao sentinel fetch`` + ``ndvi``).
    """
    lons = [p[0] for p in poligono]
    lats = [p[1] for p in poligono]
    largura_m = (max(lons) - min(lons)) * 111_320.0
    altura_m = (max(lats) - min(lats)) * 111_320.0
    # Grade de 10 m: arredonda para o número inteiro de pixels mais
    # próximo, de modo que a área da grade aproxime a área do polígono.
    colunas = max(10, min(80, int(round(largura_m / 10))))
    linhas = max(10, min(80, int(round(altura_m / 10))))
    semente = int(abs(hash(tuple(map(tuple, poligono)))) % 10_000)
    campo = gerar_campo_demo(linhas=linhas, colunas=colunas, seed=semente)
    campo.poligono = [tuple(p) for p in poligono]
    campo.origem = "sintético (simulação da interface)"
    return campo


def _resposta(analise: dict) -> dict:
    """Análise pública (sem objetos internos) + zonas em GeoJSON."""
    publica = {k: v for k, v in analise.items() if not k.startswith("_")}
    publica["zonas_geojson"] = zonas_geojson(analise)
    return publica


@app.get("/api/health")
def health() -> dict:
    """Verificação de saúde do serviço."""
    return {"status": "ok", "versao": __version__}


@app.get("/api/demo")
def demo() -> dict:
    """Análise completa do talhão de demonstração."""
    return _resposta(analisar_campo(gerar_campo_demo()))


@app.get("/api/demo/zonas")
def demo_zonas() -> dict:
    """Zonas do talhão de demonstração (GeoJSON)."""
    return zonas_geojson(analisar_campo(gerar_campo_demo()))


@app.get("/api/demo/missao")
def demo_missao(formato: str = "mavlink"):
    """Plano de voo do talhão de demonstração (MAVLink ou DJI CSV)."""
    analise = analisar_campo(gerar_campo_demo())
    rota = analise["_rota"]
    if formato == "dji":
        return PlainTextResponse(
            mission.exportar_dji_csv(rota),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=missao_dji.csv"},
        )
    if formato == "mavlink":
        return PlainTextResponse(
            mission.exportar_mavlink(rota),
            media_type="text/plain",
            headers={"Content-Disposition": "attachment; filename=missao.waypoints"},
        )
    raise HTTPException(
        status_code=400, detail="Formato inválido. Use 'mavlink' ou 'dji'."
    )


@app.post("/api/analisar")
def analisar(parametros: ParametrosAnalise) -> dict:
    """Análise de um polígono desenhado na interface (simulação)."""
    if len(parametros.poligono) < 3:
        raise HTTPException(
            status_code=400, detail="O polígono precisa de ao menos 3 vértices."
        )
    campo = _campo_de_poligono(parametros.poligono)
    analise = analisar_campo(
        campo,
        dose_referencia_l_ha=parametros.dose_referencia_l_ha,
        preco_litro=parametros.preco_litro,
        fatores_por_zona=parametros.fatores_por_zona,
        largura_faixa_m=parametros.largura_faixa_m,
        altitude_m=parametros.altitude_m,
        velocidade_ms=parametros.velocidade_ms,
        n_zonas=parametros.n_zonas,
    )
    return _resposta(analise)


@app.get("/")
def index():
    """Página inicial do web app."""
    return FileResponse(DIRETORIO_STATIC / "index.html")


app.mount("/static", StaticFiles(directory=DIRETORIO_STATIC), name="static")
