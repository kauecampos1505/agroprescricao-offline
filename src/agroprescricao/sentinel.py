"""Busca e download de imagens Sentinel-2 no Copernicus Data Space.

O acesso ao Copernicus Data Space Ecosystem é gratuito, mas exige
cadastro. Crie a conta em https://dataspace.copernicus.eu/ e informe
as credenciais por variáveis de ambiente — **nunca** embutidas no
código ou em arquivos versionados:

- ``COPERNICUS_USER`` — e-mail da conta Copernicus.
- ``COPERNICUS_PASSWORD`` — senha da conta Copernicus.

Fluxo:

1. ``buscar_produtos()`` procura cenas Sentinel-2 (S2MSI2A) que
   intersectam o polígono do talhão, no período informado, com
   cobertura de nuvens abaixo do limite.
2. ``baixar_produto()`` baixa o produto (.zip) e extrai as bandas
   B04 (vermelho), B05 (red edge) e B08 (NIR).
3. ``bandas_para_npy()`` converte as bandas JP2 para ``.npy`` quando
   o pacote opcional ``rasterio`` está instalado; sem ele, o download
   é concluído e o usuário recebe instruções de conversão.

Sem credenciais, use o modo de demonstração (``agroprescricao demo``),
que gera um talhão sintético e roda o pipeline completo sem rede.
"""

from __future__ import annotations

import os
import zipfile
from dataclasses import dataclass
from pathlib import Path

import requests

TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
CATALOG_URL = "https://catalogue.dataspace.copernicus.eu/odata/v1/Products"
DOWNLOAD_URL = (
    "https://catalogue.dataspace.copernicus.eu/odata/v1/Products({id})/$value"
)

BANDAS_NECESSARIAS = {"B04": "vermelho", "B05": "red_edge", "B08": "nir"}


@dataclass
class ProdutoSentinel:
    """Uma cena Sentinel-2 encontrada no catálogo."""

    id: str
    nome: str
    data: str
    cobertura_nuvens: float

    def __str__(self) -> str:  # pragma: no cover - formatação
        return f"{self.nome} ({self.data[:10]}, nuvens {self.cobertura_nuvens:.1f}%)"


def obter_token(usuario: str | None = None, senha: str | None = None) -> str:
    """Autentica no Copernicus e retorna o token de acesso."""
    usuario = usuario or os.environ.get("COPERNICUS_USER")
    senha = senha or os.environ.get("COPERNICUS_PASSWORD")
    if not usuario or not senha:
        raise RuntimeError(
            "Credenciais do Copernicus não informadas. Defina as variáveis "
            "de ambiente COPERNICUS_USER e COPERNICUS_PASSWORD. "
            "Crie a conta gratuita em https://dataspace.copernicus.eu/"
        )
    resposta = requests.post(
        TOKEN_URL,
        data={
            "client_id": "cdse-public",
            "grant_type": "password",
            "username": usuario,
            "password": senha,
        },
        timeout=60,
    )
    resposta.raise_for_status()
    return str(resposta.json()["access_token"])


def buscar_produtos(
    token: str,
    poligono_wkt: str,
    data_inicio: str,
    data_fim: str,
    nuvens_max: float = 20.0,
    limite: int = 10,
) -> list[ProdutoSentinel]:
    """Busca cenas Sentinel-2 (nível L2A) para o polígono e o período.

    ``poligono_wkt`` é o polígono do talhão em WKT (EPSG:4326).
    As datas usam o formato ISO ``AAAA-MM-DD``.
    """
    filtro = (
        "Collection/Name eq 'SENTINEL-2' "
        f"and OData.CSC.Intersects(area=geography'SRID=4326;{poligono_wkt}') "
        f"and ContentDate/Start gt {data_inicio}T00:00:00.000Z "
        f"and ContentDate/Start lt {data_fim}T23:59:59.999Z "
        f"and Attributes/OData.CSC.DoubleAttribute/any(att:att/Name eq 'cloudCover' "
        f"and att/OData.CSC.DoubleAttribute/Value le {nuvens_max})"
    )
    resposta = requests.get(
        CATALOG_URL,
        params={
            "$filter": filtro,
            "$top": limite,
            "$orderby": "ContentDate/Start desc",
        },
        headers={"Authorization": f"Bearer {token}"},
        timeout=60,
    )
    resposta.raise_for_status()
    produtos = []
    for item in resposta.json().get("value", []):
        atributos = {a["Name"]: a["Value"] for a in item.get("Attributes", [])}
        produtos.append(
            ProdutoSentinel(
                id=str(item["Id"]),
                nome=str(item["Name"]),
                data=str(item.get("ContentDate", {}).get("Start", "")),
                cobertura_nuvens=float(atributos.get("cloudCover", -1.0)),
            )
        )
    return produtos


def baixar_produto(token: str, produto: ProdutoSentinel, destino: Path) -> Path:
    """Baixa o produto Sentinel-2 (.zip) para o diretório de destino."""
    destino.mkdir(parents=True, exist_ok=True)
    caminho = destino / f"{produto.nome}.zip"
    if caminho.exists():
        return caminho
    url = DOWNLOAD_URL.format(id=produto.id)
    with requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        stream=True,
        timeout=300,
    ) as resposta:
        resposta.raise_for_status()
        with open(caminho, "wb") as arquivo:
            for bloco in resposta.iter_content(chunk_size=1 << 20):
                arquivo.write(bloco)
    return caminho


def bandas_para_npy(caminho_zip: Path, saida: Path) -> dict[str, Path]:
    """Extrai B04, B05 e B08 do produto e salva como ``.npy``.

    Exige o pacote opcional ``rasterio`` (``pip install rasterio``).
    Sem ele, levanta ``RuntimeError`` com instruções.
    """
    try:
        import rasterio
    except ImportError as erro:  # pragma: no cover - depende do ambiente
        raise RuntimeError(
            "A conversão de bandas JP2 para .npy exige o pacote opcional "
            "'rasterio' (pip install rasterio). O produto já foi baixado em "
            f"{caminho_zip}; converta as bandas B04, B05 e B08 manualmente "
            "ou instale o rasterio e rode o comando novamente."
        ) from erro
    import numpy as np

    saida.mkdir(parents=True, exist_ok=True)
    caminhos: dict[str, Path] = {}
    with zipfile.ZipFile(caminho_zip) as zf:
        nomes = [n for n in zf.namelist() if n.endswith(".jp2")]
        for banda in BANDAS_NECESSARIAS:
            candidatos = [n for n in nomes if f"_{banda}_" in n]
            if not candidatos:
                raise RuntimeError(f"Banda {banda} não encontrada no produto.")
            with zf.open(candidatos[0]) as fonte:
                with rasterio.open(fonte) as src:
                    matriz = src.read(1).astype(np.float64)
            destino = saida / f"{banda}.npy"
            np.save(destino, matriz)
            caminhos[banda] = destino
    return caminhos
