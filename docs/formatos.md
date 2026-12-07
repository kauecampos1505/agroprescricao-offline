# Formatos de arquivo — AgroPrescrição Offline

## GeoJSON do talhão

Polígono do talhão em GeoJSON (EPSG:4326, coordenadas `[longitude, latitude]`), usado pela CLI e pelo web app:

```json
{
  "type": "Feature",
  "properties": {"nome": "Talhão 1"},
  "geometry": {
    "type": "Polygon",
    "coordinates": [
      [[-38.968, -12.258], [-38.9635, -12.258], [-38.9635, -12.2535], [-38.968, -12.2535], [-38.968, -12.258]]
    ]
  }
}
```

## Bandas (.npy)

As bandas espectrais circulam como arquivos `.npy` (NumPy), com reflectância em ponto flutuante:

- `B04.npy` — vermelho (665 nm, 10 m/px).
- `B05.npy` — red edge (705 nm, 20 m/px).
- `B08.npy` — infravermelho próximo (842 nm, 10 m/px).

O comando `sentinel fetch` baixa o produto Sentinel-2 e, com o pacote opcional `rasterio`, converte as bandas JP2 para `.npy` no diretório `data/bandas/`.

## NDVI (.npz)

O comando `ndvi` gera um `.npz` com as chaves `ndvi` e, opcionalmente, `ndre`. Os valores ficam no intervalo [-1, 1]; `NaN` marca pixels inválidos.

## MAVLink `.waypoints` (QGC WPL 110)

Arquivo de texto com uma linha de cabeçalho e uma linha por waypoint, separadas por tabulação:

```
QGC WPL 110
seq	current	frame	command	param1	param2	param3	param4	lat	lon	alt	autocontinue
```

- `frame = 3` — GLOBAL_RELATIVE_ALT (altitude relativa ao ponto de decolagem).
- `command = 16` — MAV_CMD_NAV_WAYPOINT.
- `command = 22` — MAV_CMD_NAV_TAKEOFF (segunda linha, no ponto inicial).
- `command = 21` — MAV_CMD_NAV_LAND (última linha, no ponto final).
- A primeira linha (seq 0) é o ponto inicial (home).

Compatível com ArduPilot, Mission Planner e QGroundControl. **Revise sempre os waypoints e a altitude antes de voar.**

## DJI CSV

CSV com o plano de voo, uma linha por waypoint:

```csv
latitude,longitude,altitude_m,velocidade_ms,acao
-12.2557500,-38.9677700,3.0,5.0,transito
-12.2557500,-38.9637300,3.0,5.0,pulverizar
```

A coluna `acao` indica o trecho: `pulverizar` nos segmentos de aplicação e `transito` nos deslocamentos. Os aplicativos DJI (SmartFarm, Pilot) têm formatos de importação próprios que variam por versão — este CSV é um formato aberto e documentado, pensado para conversão e conferência. A exportação nativa para DJI SmartFarm está no roadmap.

## Prescrição (.json)

O arquivo `prescricao.json` gerado pelo comando `demo` contém a análise completa: campo, estatísticas de NDVI/NDRE, zonas, tabela de prescrição, economia e missão (waypoints). É o mesmo JSON devolvido pela API do web app (`GET /api/demo`).
