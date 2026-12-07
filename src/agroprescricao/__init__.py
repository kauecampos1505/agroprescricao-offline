"""AgroPrescrição Offline.

Prescrição de pulverização a taxa variável para o pequeno e médio
produtor brasileiro, a partir de imagens gratuitas do satélite
Sentinel-2 (Copernicus), com plano de missão para drone e relatório
de economia. Funciona offline no campo: o satélite é baixado em casa
e o mapa de prescrição é levado pronto para o talhão.
"""

from agroprescricao import indices, mission, prescription, sentinel, zones
from agroprescricao.demo import campo_demo, gerar_campo_demo

__version__ = "0.1.0"
__author__ = "Kauê Cerqueira Martins Campos"
__all__ = [
    "indices",
    "mission",
    "prescription",
    "sentinel",
    "zones",
    "campo_demo",
    "gerar_campo_demo",
    "__version__",
]
