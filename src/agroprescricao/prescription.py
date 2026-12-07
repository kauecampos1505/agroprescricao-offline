"""Mapa de prescrição de pulverização a taxa variável.

A lógica é simples e auditável: cada zona de vigor recebe um fator
multiplicador sobre a dose de referência (L/ha) definida pelo usuário
— sempre com base na recomendação do rótulo do produto e, idealmente,
com a validação de um agrônomo.

Fatores padrão (editáveis):

- Zona 1 (baixo vigor): 1,25 x a dose de referência.
- Zona 2 (vigor médio): 1,00 x a dose de referência.
- Zona 3 (alto vigor): 0,70 x a dose de referência.

A dose de referência e os fatores são parâmetros, nunca valores
fixos no código: o produtor ajusta conforme o produto, a cultura e
a recomendação técnica.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray


@dataclass
class Prescricao:
    """Prescrição de taxa variável para um talhão."""

    dose_referencia_l_ha: float
    fatores_por_zona: dict[int, float] = field(
        default_factory=lambda: {1: 1.25, 2: 1.0, 3: 0.7}
    )
    preco_litro: float = 0.0
    zonas: list[dict] = field(default_factory=list)

    def dose_zona(self, zona: int) -> float:
        """Dose em L/ha para uma zona (1 = baixo vigor)."""
        fator = self.fatores_por_zona.get(zona, 1.0)
        return round(self.dose_referencia_l_ha * fator, 2)

    def volume_total_litros(self) -> float:
        """Volume total de calda (L) somando todas as zonas."""
        total = 0.0
        for zona in self.zonas:
            total += self.dose_zona(int(zona["zona"])) * float(zona["area_ha"])
        return round(total, 2)

    def custo_total(self) -> float:
        """Custo total (R$) da aplicação a taxa variável."""
        return round(self.volume_total_litros() * self.preco_litro, 2)

    def tabela(self) -> list[dict]:
        """Tabela de prescrição por zona, pronta para exibição/exportação."""
        linhas = []
        for zona in self.zonas:
            dose = self.dose_zona(int(zona["zona"]))
            volume = round(dose * float(zona["area_ha"]), 2)
            linhas.append(
                {
                    "zona": int(zona["zona"]),
                    "area_ha": float(zona["area_ha"]),
                    "ndvi_medio": float(zona["ndvi_medio"]),
                    "fator": self.fatores_por_zona.get(int(zona["zona"]), 1.0),
                    "dose_l_ha": dose,
                    "volume_litros": volume,
                    "custo": round(volume * self.preco_litro, 2),
                }
            )
        return linhas


def mapa_doses(
    rotulos: NDArray[np.int64], prescricao: Prescricao
) -> NDArray[np.float64]:
    """Matriz de doses (L/ha) por pixel, a partir dos rótulos de zona."""
    doses = np.zeros(rotulos.shape, dtype=np.float64)
    for zona, fator in prescricao.fatores_por_zona.items():
        doses[rotulos == (zona - 1)] = prescricao.dose_referencia_l_ha * fator
    doses[rotulos < 0] = np.nan
    return doses
