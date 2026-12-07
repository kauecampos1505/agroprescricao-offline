# API do web app — AgroPrescrição Offline

Base local: `http://127.0.0.1:8000`

## `GET /api/health`

```json
{"status": "ok", "versao": "0.1.0"}
```

## `GET /api/demo`

Análise completa do talhão de demonstração (JSON). Campos principais:

```json
{
  "campo": {"poligono": [[-38.968, -12.258]], "area_ha": 24.5, "origem": "sintético (demonstração)"},
  "ndvi": {"min": 0.1, "max": 0.9, "media": 0.55, "mediana": 0.55, "desvio_padrao": 0.1},
  "zonas": [{"zona": 1, "pixels": 500, "area_ha": 5.0, "ndvi_medio": 0.3}],
  "prescricao": [{"zona": 1, "area_ha": 5.0, "ndvi_medio": 0.3, "fator": 1.25, "dose_l_ha": 125.0, "volume_litros": 625.0, "custo": 1562.5}],
  "economia": {"volume_uniforme_litros": 2000.0, "volume_variavel_litros": 1975.0, "economia_litros": 25.0, "economia_reais": 62.5, "economia_percentual": 1.25},
  "missao": {"waypoints": 198, "distancia_m": 12345.6, "tempo_estimado_min": 41.2},
  "zonas_geojson": {"type": "FeatureCollection", "features": []}
}
```

## `GET /api/demo/zonas`

Zonas do talhão de demonstração em GeoJSON (`MultiPolygon` por zona, com a propriedade `cor`).

## `GET /api/demo/missao?formato=mavlink|dji`

Download do plano de voo: `missao.waypoints` (MAVLink, padrão) ou `missao_dji.csv`.

## `POST /api/analisar`

Analisa um polígono desenhado na interface. O NDVI é sintético e determinístico (simulação) — para dados reais de satélite, use a CLI.

```json
{
  "poligono": [[-38.968, -12.258], [-38.9635, -12.258], [-38.9635, -12.2535], [-38.968, -12.2535]],
  "dose_referencia_l_ha": 100.0,
  "preco_litro": 2.5,
  "fatores_por_zona": {"1": 1.25, "2": 1.0, "3": 0.7},
  "largura_faixa_m": 5.0,
  "altitude_m": 3.0,
  "velocidade_ms": 5.0,
  "n_zonas": 3
}
```

Resposta: o mesmo formato de `GET /api/demo`.
