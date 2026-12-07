<p align="center">
  <img src="assets/logo.png" alt="AgroPrescrição Offline" width="180" />
</p>

<h1 align="center">AgroPrescrição Offline</h1>

<p align="center"><em>Do satélite ao drone, offline e em português.</em></p>

<p align="center">
  <strong>Prescrição de pulverização a taxa variável para o pequeno e médio produtor brasileiro — a partir de imagens gratuitas do satélite Sentinel-2, com plano de missão para drone e relatório de economia.</strong>
</p>

<p align="center">
  <a href="https://github.com/kauecampos1505/agroprescricao-offline/actions/workflows/ci.yml"><img src="https://github.com/kauecampos1505/agroprescricao-offline/actions/workflows/ci.yml/badge.svg" alt="CI" /></a>
  <img src="https://img.shields.io/badge/licen%C3%A7a-MIT-green" alt="Licença MIT" />
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+" />
  <img src="https://img.shields.io/badge/idioma-pt--BR-brightgreen" alt="Em português" />
</p>

<p align="center">
  <a href="README.en.md">English summary</a> ·
  <a href="#início-rápido">Início rápido</a> ·
  <a href="#como-funciona">Como funciona</a> ·
  <a href="#status">Status</a>
</p>

---

## O problema

O pequeno e médio produtor brasileiro voa drone ou contrata pulverização, mas decide a dose "no olho" — ou paga software em nuvem em dólar. O Pix4Dfields, referência do mercado, custa cerca de **US$ 111/mês** (mais de **US$ 1.300/ano** por produtor, só de software). O satélite **Sentinel-2** é gratuito, revisita o Brasil a cada ~5 dias e ninguém tinha empacotado o caminho completo — satélite → zonas → prescrição → missão de drone → economia — num fluxo só, **offline e em português**.

O AgroPrescrição Offline é esse fluxo. Gratuito, open-source (MIT), feito para rodar no campo sem internet.

## Status

| Recurso | Estado |
|---|---|
| Cálculo de NDVI/NDRE a partir de bandas Sentinel-2 | ✅ Funciona |
| Zonagem do talhão em 3 zonas de vigor (k-means) | ✅ Funciona |
| Mapa de prescrição com dose por zona (editável) | ✅ Funciona |
| Plano de voo vai-e-vem (MAVLink `.waypoints` + CSV DJI) | ✅ Funciona |
| Relatório de economia (uniforme vs. taxa variável) | ✅ Funciona |
| Web app local com mapa interativo e doses editáveis | ✅ Funciona |
| Busca e download de cenas no Copernicus Data Space | ✅ Funciona (conta gratuita) |
| Talhão de demonstração (sem conta, sem drone, sem internet) | ✅ Funciona |
| Validação em campo real com drone e agrônomo | 🔜 Roadmap |
| Calibração da prescrição por cultura e estádio | 🔜 Roadmap |
| NDRE com reamostragem da banda B05 (20 m → 10 m) | 🔜 Roadmap |

> **Honestidade:** os valores do modo de demonstração são **sintéticos** e servem para mostrar o fluxo. A prescrição gerada pelo software é uma sugestão técnica inicial — **valide sempre a dose com um agrônomo** e siga o rótulo do produto antes de aplicar. Nenhum número de economia deste README foi medido em campo.

## Início rápido

### Opção 1 — Docker (recomendado)

```bash
git clone https://github.com/kauecampos1505/agroprescricao-offline.git
cd agroprescricao-offline
docker compose up
```

Abra **http://localhost:8000** no navegador.

### Opção 2 — Python

```bash
git clone https://github.com/kauecampos1505/agroprescricao-offline.git
cd agroprescricao-offline
python -m venv .venv && source .venv/bin/activate
pip install -e ".[web]"
agroprescricao demo --out saida-demo   # pipeline completo, sem conta e sem drone
agroprescricao serve                    # web app em http://127.0.0.1:8000
```

## Como funciona

```mermaid
flowchart LR
    A[Sentinel-2\nCopernicus\n(gratuito)] --> B[Bandas B04, B05, B08]
    B --> C[NDVI / NDRE]
    C --> D[Zonas de vigor\nk-means · 3 zonas]
    D --> E[Prescrição\nL/ha por zona]
    E --> F[Missão do drone\nMAVLink + DJI]
    E --> G[Relatório de economia\nlitros e R$]
```

1. **Satélite** — baixe cenas Sentinel-2 gratuitas do [Copernicus Data Space](https://dataspace.copernicus.eu/) (conta gratuita) ou use o talhão de demonstração.
2. **NDVI/NDRE** — índices de vegetação calculados das bandas B04 (vermelho), B05 (red edge) e B08 (infravermelho próximo).
3. **Zonas** — o talhão é dividido em 3 zonas de vigor por k-means determinístico: baixo vigor (dose maior), vigor médio (dose de referência) e alto vigor (dose menor).
4. **Prescrição** — cada zona recebe um fator sobre a dose de referência (padrão: 1,25x / 1,0x / 0,70x, editável).
5. **Missão** — rota vai-e-vem cobrindo o talhão, exportada em MAVLink `.waypoints` (ArduPilot/Mission Planner/QGroundControl) e CSV (DJI).
6. **Economia** — comparação transparente entre dose uniforme e taxa variável, em litros e reais.

**Offline no campo:** baixe o satélite em casa, gere o mapa e leve o arquivo da missão pronto. O cálculo não precisa de internet — só os tiles do mapa do web app usam rede.

## Uso

### CLI

```bash
# Demonstração completa (gera prescrição, missão e relatório)
agroprescricao demo --dose 100 --preco 2.50 --out saida-demo

# Baixar cenas Sentinel-2 (precisa das credenciais do Copernicus)
export COPERNICUS_USER="voce@email.com"
export COPERNICUS_PASSWORD="sua-senha"
agroprescricao sentinel fetch --geojson talhao.geojson --inicio 2026-01-01 --fim 2026-01-31 --out data

# Calcular NDVI a partir de bandas .npy
agroprescricao ndvi --nir data/bandas/B08.npy --vermelho data/bandas/B04.npy --out ndvi.npz

# Dividir o NDVI em zonas
agroprescricao zonas --ndvi ndvi.npz --zonas 3 --out rotulos.npy

# Gerar o plano de voo de um talhão
agroprescricao missao --geojson talhao.geojson --faixa 5 --altitude 3 --out missao.waypoints
```

### Web app

```bash
agroprescricao serve
```

Abra http://127.0.0.1:8000: desenhe o talhão no mapa (ou carregue a demonstração), ajuste a dose, o preço da calda, a faixa e a altitude, e baixe a missão em MAVLink ou CSV. Veja a [documentação da API](docs/api.md).

## Estrutura do projeto

```
agroprescricao-offline/
├── src/agroprescricao/     # Pacote Python (CLI + núcleo)
│   ├── cli.py              # Interface de linha de comando
│   ├── indices.py          # NDVI / NDRE
│   ├── zones.py            # Zonagem por k-means
│   ├── prescription.py     # Mapa de prescrição (L/ha por zona)
│   ├── mission.py          # Rota vai-e-vem, MAVLink e DJI CSV
│   ├── economy.py          # Relatório de economia
│   ├── sentinel.py         # Cliente do Copernicus Data Space
│   ├── demo.py             # Talhão sintético de demonstração
│   ├── pipeline.py         # Orquestração do fluxo completo
│   └── web.py              # Web app local (FastAPI)
├── web/static/             # Interface web (Leaflet, pt-BR)
├── assets/                 # Logo (PNG 1024x1024 e SVG)
├── examples/               # Saídas da demonstração
├── tests/                  # Testes automatizados (pytest)
└── docs/                   # Formatos de arquivo e arquitetura
```

## Formatos de arquivo

Os formatos de missão estão documentados em [docs/formatos.md](docs/formatos.md):

- **MAVLink `.waypoints`** (QGC WPL 110): `seq, current, frame, command, param1–4, lat, lon, alt, autocontinue`. Comandos 16 (waypoint), 22 (decolagem) e 21 (pouso).
- **DJI CSV**: `latitude, longitude, altitude_m, velocidade_ms, acao`.

## Desenvolvimento

```bash
pip install -e ".[dev]"
pytest -q        # testes
ruff check src tests   # lint
```

Veja [CONTRIBUTING.md](CONTRIBUTING.md) para o guia de contribuição e [SECURITY.md](SECURITY.md) para reportar vulnerabilidades.

## Roadmap

- [ ] Validação em campo real com drone ArduPilot e agrônomo parceiro
- [ ] Calibração da prescrição por cultura (soja, milho, algodão) e estádio
- [ ] Reamostragem da banda B05 (20 m) para 10 m no cálculo do NDRE
- [ ] Máscara de nuvens automática na seleção de cenas
- [ ] Suporte a NDVI a partir de GeoTIFF direto (sem conversão manual)
- [ ] Exportação para DJI SmartFarm (formato nativo)
- [ ] App mobile offline (PWA) para uso no campo

## Licença

MIT — veja [LICENSE](LICENSE). Autor: **Kauê Cerqueira Martins Campos** (Feira de Santana, Bahia, Brasil).
