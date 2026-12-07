# Changelog — AgroPrescrição Offline

Todas as mudanças relevantes deste projeto são documentadas aqui, em português. O formato segue o [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/) e o versionamento segue o [Versionamento Semântico](https://semver.org/lang/pt-BR/).

## [0.1.0] — 2026-12-07

### Adicionado

- Cálculo de NDVI e NDRE a partir de bandas Sentinel-2 (B04, B05, B08).
- Zonagem do talhão em 3 zonas de vigor com k-means determinístico (numpy puro).
- Mapa de prescrição de taxa variável com dose por zona editável (fatores padrão 1,25x / 1,0x / 0,70x).
- Plano de voo vai-e-vem (boustrophedon) com exportação MAVLink `.waypoints` (QGC WPL 110) e CSV DJI.
- Relatório de economia: dose uniforme vs. taxa variável, em litros e reais.
- Cliente do Copernicus Data Space: busca e download de cenas Sentinel-2 (conta gratuita, credenciais por variável de ambiente).
- Talhão de demonstração sintético e determinístico (Feira de Santana/BA, ~24,5 ha) — o projeto roda completo sem conta, sem drone e sem internet.
- Web app local (FastAPI) com mapa interativo (Leaflet), desenho de talhão, tabela de doses editável, relatório de economia e download da missão.
- CLI completa: `demo`, `sentinel fetch`, `ndvi`, `zonas`, `missao`, `serve`.
- Testes automatizados (pytest) cobrindo índices, zonagem, prescrição, economia, missão, Copernicus (simulado) e pipeline de ponta a ponta.
- Documentação: README em pt-BR e resumo em inglês, guia de contribuição, código de conduta, política de segurança, formatos de arquivo e arquitetura.
- Docker e docker-compose para rodar o web app com um comando.
- CI no GitHub Actions (Python 3.10–3.13, ruff + pytest + demonstração de ponta a ponta).
- Logo oficial (PNG 1024×1024 e SVG).

### Conhecido / Roadmap

- Validação em campo real com drone e agrônomo ainda não realizada.
- Calibração da prescrição por cultura e estádio ainda não implementada.
- NDRE calculado sem reamostragem da banda B05 (20 m) para 10 m.
- Sem máscara de nuvens automática na seleção de cenas.
