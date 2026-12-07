"""Configuração de testes: garante que o pacote em src/ é importável."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
