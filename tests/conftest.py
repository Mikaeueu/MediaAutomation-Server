"""Configuracao dos testes: banco e chave em pasta temporaria, nunca o data/ real."""

import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
_TMP = Path(tempfile.mkdtemp(prefix="mas-testes-"))

# Antes de importar o app: get_settings() e cacheado no primeiro uso.
os.environ["DATABASE_PATH"] = str(_TMP / "app.db")
os.environ["SECRET_KEY"] = ""  # forca a geracao da chave aleatoria
os.environ["DEFAULT_USER"] = "midiadm"
os.environ["DEFAULT_PASSWORD"] = "123321"
os.chdir(RAIZ)  # StaticFiles/templates usam caminho relativo
sys.path.insert(0, str(RAIZ))

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402


@pytest.fixture(scope="session")
def pasta_dados() -> Path:
    return _TMP


@pytest.fixture()
def cliente():
    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture()
def logado(cliente):
    r = cliente.post("/api/auth/login", json={"username": "midiadm", "password": "123321"})
    assert r.status_code == 200, r.text
    return cliente
