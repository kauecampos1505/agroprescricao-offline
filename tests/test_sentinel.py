"""Testes do cliente Copernicus (com HTTP simulado — sem rede)."""

from unittest.mock import MagicMock, patch

import pytest

from agroprescricao import sentinel


def test_obter_token_exige_credenciais(monkeypatch):
    monkeypatch.delenv("COPERNICUS_USER", raising=False)
    monkeypatch.delenv("COPERNICUS_PASSWORD", raising=False)
    with pytest.raises(RuntimeError, match="COPERNICUS_USER"):
        sentinel.obter_token()


def test_obter_token_ok():
    resposta = MagicMock()
    resposta.json.return_value = {"access_token": "token-teste"}
    with patch("agroprescricao.sentinel.requests.post", return_value=resposta) as post:
        token = sentinel.obter_token("usuario@teste.com", "senha")
    assert token == "token-teste"
    post.assert_called_once()


def test_buscar_produtos_parse():
    resposta = MagicMock()
    resposta.json.return_value = {
        "value": [
            {
                "Id": "abc-123",
                "Name": "S2A_MSIL2A_20260101T130231_N0511_R032_T23LLG_20260101T170000",
                "ContentDate": {"Start": "2026-01-01T13:02:31.000Z"},
                "Attributes": [{"Name": "cloudCover", "Value": 8.5}],
            }
        ]
    }
    with patch("agroprescricao.sentinel.requests.get", return_value=resposta):
        wkt = (
            "POLYGON((-38.968 -12.258, -38.963 -12.258, "
            "-38.963 -12.253, -38.968 -12.253, -38.968 -12.258))"
        )
        produtos = sentinel.buscar_produtos(
            "token",
            wkt,
            "2026-01-01",
            "2026-01-31",
        )
    assert len(produtos) == 1
    assert produtos[0].id == "abc-123"
    assert produtos[0].cobertura_nuvens == pytest.approx(8.5)


def test_bandas_para_npy_sem_rasterio(tmp_path, monkeypatch):
    import sys
    import zipfile

    caminho_zip = tmp_path / "produto.zip"
    with zipfile.ZipFile(caminho_zip, "w") as zf:
        zf.writestr("T23LLG_20260101T130231_B04_10m.jp2", b"fake")
    # Simula o rasterio ausente, mesmo com ele instalado no ambiente.
    monkeypatch.setitem(sys.modules, "rasterio", None)
    with pytest.raises(RuntimeError, match="rasterio"):
        sentinel.bandas_para_npy(caminho_zip, tmp_path / "bandas")
