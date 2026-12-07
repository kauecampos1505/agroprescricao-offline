# Arquitetura — AgroPrescrição Offline

## Visão geral

O projeto tem três superfícies sobre um mesmo núcleo de cálculo:

```mermaid
flowchart TB
    subgraph Nucleo["Núcleo (src/agroprescricao)"]
        indices["indices.py\nNDVI / NDRE"]
        zones["zones.py\nk-means"]
        presc["prescription.py\nL/ha por zona"]
        mission["mission.py\nrota + MAVLink/DJI"]
        economy["economy.py\nrelatório"]
        sentinel["sentinel.py\nCopernicus"]
        demo["demo.py\ntalhão sintético"]
        pipeline["pipeline.py\norquestração"]
    end
    CLI["CLI (cli.py)"] --> Nucleo
    WEB["Web app (web.py + web/static)"] --> Nucleo
    indices --> zones
    zones --> presc
    presc --> economy
    presc --> mission
    sentinel --> indices
    demo --> indices
    pipeline --> indices
    pipeline --> zones
    pipeline --> presc
    pipeline --> mission
    pipeline --> economy
```

## Decisões de design

- **Dependências mínimas no núcleo.** NDVI, k-means e geometria usam apenas `numpy` (e a biblioteca padrão). O núcleo não depende de `scikit-learn`, `rasterio` ou `fastapi` — esses são opcionais e só entram nas bordas (conversão de bandas e web app). Isso mantém a instalação leve e o cálculo auditável.
- **k-means próprio e determinístico.** A zonagem usa uma implementação de k-means em numpy puro, com inicialização por quantis e semente fixa. O mesmo talhão sempre gera o mesmo mapa de zonas — importante para reprodutibilidade e para testes.
- **Dose como parâmetro, nunca como constante.** A dose de referência e os fatores por zona são parâmetros de entrada (CLI, API e interface). O código não decide quanto pulverizar: quem decide é o produtor com o agrônomo, com base no rótulo do produto.
- **Dados sintéticos determinísticos.** O talhão de demonstração usa semente fixa e um padrão espacial conhecido (gradiente + mancha de baixo vigor). Qualquer pessoa reproduz exatamente os mesmos números, o que torna os exemplos e os testes confiáveis.
- **Offline por padrão.** Todo o cálculo roda local. A única parte que usa rede é o download do Sentinel-2 (feito em casa, antes de ir ao campo) e os tiles do mapa do web app. Sem internet, o CLI funciona por completo e o web app mantém tabela, relatório e downloads.
- **Sem credenciais no código.** As credenciais do Copernicus chegam por variáveis de ambiente. O repositório não contém nenhuma chave, senha ou token.

## API do web app

| Rota | Método | Descrição |
|---|---|---|
| `/` | GET | Interface web |
| `/api/health` | GET | Verificação de saúde |
| `/api/demo` | GET | Análise completa do talhão de demonstração |
| `/api/demo/zonas` | GET | Zonas em GeoJSON |
| `/api/demo/missao?formato=mavlink\|dji` | GET | Plano de voo para download |
| `/api/analisar` | POST | Análise de um polígono desenhado (simulação com NDVI sintético) |

## Testes

`pytest` cobre: índices (valores conhecidos e limites), zonagem (separação, determinismo e áreas), prescrição e economia (aritmética dos volumes e custos, incluindo o caso de economia negativa), missão (formato MAVLink e DJI, cobertura do polígono, alternância de sentido), Copernicus (HTTP simulado) e o pipeline de ponta a ponta via CLI. Testes não fazem requisições de rede.
