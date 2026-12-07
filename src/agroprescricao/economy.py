"""Relatório de economia: dose uniforme vs. dose variável.

Compara o volume de calda e o custo da aplicação uniforme (a mesma
dose em todo o talhão) com a aplicação a taxa variável (dose por
zona, conforme o mapa de prescrição).

A economia é real quando a dose média ponderada da prescrição é
menor que a dose de referência — o que acontece quando as zonas de
alto vigor (dose reduzida) compensam as de baixo vigor. Se a
distribuição das zonas for desfavorável, o relatório mostra isso com
a mesma transparência: a economia pode ser zero ou negativa, e o
valor de referência é a aplicação uniforme.
"""

from __future__ import annotations

from dataclasses import dataclass

from agroprescricao.prescription import Prescricao


@dataclass
class RelatorioEconomia:
    """Comparação entre aplicação uniforme e a taxa variável."""

    area_total_ha: float
    dose_referencia_l_ha: float
    volume_uniforme_litros: float
    volume_variavel_litros: float
    preco_litro: float
    custo_uniforme: float
    custo_variavel: float
    economia_litros: float
    economia_reais: float
    economia_percentual: float

    def linhas(self) -> list[dict]:
        """Linhas do relatório, prontas para tabela ou Markdown."""
        return [
            {
                "cenario": "Dose uniforme",
                "volume_litros": self.volume_uniforme_litros,
                "custo": self.custo_uniforme,
            },
            {
                "cenario": "Taxa variável",
                "volume_litros": self.volume_variavel_litros,
                "custo": self.custo_variavel,
            },
            {
                "cenario": "Economia",
                "volume_litros": self.economia_litros,
                "custo": self.economia_reais,
            },
        ]

    def para_markdown(self) -> str:
        """Relatório em Markdown."""
        vol_uni = f"{self.volume_uniforme_litros:.1f}"
        vol_var = f"{self.volume_variavel_litros:.1f}"
        eco_l = f"{self.economia_litros:.1f}"
        cus_uni = f"{self.custo_uniforme:.2f}"
        cus_var = f"{self.custo_variavel:.2f}"
        eco_r = f"{self.economia_reais:.2f}"
        return (
            "# Relatório de economia — dose uniforme vs. taxa variável\n\n"
            f"- Área total: **{self.area_total_ha:.2f} ha**\n"
            f"- Dose de referência: **{self.dose_referencia_l_ha:.1f} L/ha**\n"
            f"- Preço da calda: **R$ {self.preco_litro:.2f}/L**\n\n"
            "| Cenário | Volume (L) | Custo (R$) |\n"
            "|---|---:|---:|\n"
            f"| Dose uniforme | {vol_uni} | {cus_uni} |\n"
            f"| Taxa variável | {vol_var} | {cus_var} |\n"
            f"| **Economia** | **{eco_l}** | **{eco_r}** |\n\n"
            f"Economia de **{self.economia_percentual:.1f}%** sobre o volume "
            "da aplicação uniforme.\n"
        )


def calcular_economia(
    prescricao: Prescricao, area_total_ha: float
) -> RelatorioEconomia:
    """Calcula o relatório de economia a partir da prescrição."""
    volume_uniforme = round(prescricao.dose_referencia_l_ha * area_total_ha, 2)
    volume_variavel = prescricao.volume_total_litros()
    custo_uniforme = round(volume_uniforme * prescricao.preco_litro, 2)
    custo_variavel = prescricao.custo_total()
    economia_litros = round(volume_uniforme - volume_variavel, 2)
    economia_reais = round(custo_uniforme - custo_variavel, 2)
    economia_percentual = (
        round(economia_litros / volume_uniforme * 100.0, 1)
        if volume_uniforme > 0
        else 0.0
    )
    return RelatorioEconomia(
        area_total_ha=round(area_total_ha, 4),
        dose_referencia_l_ha=prescricao.dose_referencia_l_ha,
        volume_uniforme_litros=volume_uniforme,
        volume_variavel_litros=volume_variavel,
        preco_litro=prescricao.preco_litro,
        custo_uniforme=custo_uniforme,
        custo_variavel=custo_variavel,
        economia_litros=economia_litros,
        economia_reais=economia_reais,
        economia_percentual=economia_percentual,
    )
