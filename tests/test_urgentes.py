"""Login com limite de tentativas e config do Holyrics guardada no banco."""

import json

import pytest

from app.core import holyrics_store
from app.routers.auth import limite_login


@pytest.fixture(autouse=True)
def _zera_limite():
    limite_login.limpar()
    yield
    limite_login.limpar()


def test_login_bloqueia_depois_de_5_erros(cliente):
    for _ in range(5):
        r = cliente.post("/api/auth/login", json={"username": "midiadm", "password": "x"})
        assert r.status_code == 401
    r = cliente.post("/api/auth/login", json={"username": "midiadm", "password": "123321"})
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0


def test_acerto_zera_os_erros(cliente):
    for _ in range(4):
        cliente.post("/api/auth/login", json={"username": "midiadm", "password": "x"})
    r = cliente.post("/api/auth/login", json={"username": "midiadm", "password": "123321"})
    assert r.status_code == 200
    r = cliente.post("/api/auth/login", json={"username": "midiadm", "password": "x"})
    assert r.status_code == 401  # contagem recomecou


def test_config_holyrics_fica_no_banco(logado, tmp_path, monkeypatch):
    monkeypatch.setattr(holyrics_store, "ARQUIVO_ANTIGO", tmp_path / "nao-existe.json")
    r = logado.put("/api/holyrics/config", json={"host": "10.0.0.5", "port": 8092, "token": "abc"})
    assert r.status_code == 200 and r.json()["data"]["is_configured"]
    assert not (tmp_path / "nao-existe.json").exists()
    dados = logado.get("/api/holyrics/config").json()["data"]
    assert (dados["host"], dados["port"], dados["token"]) == ("10.0.0.5", 8092, "abc")


def test_importa_o_json_antigo_uma_vez(cliente, tmp_path, monkeypatch):
    antigo = tmp_path / "holyrics_config.json"
    antigo.write_text(json.dumps({"host": "pc-som", "port": 8091, "token": "velho"}))
    monkeypatch.setattr(holyrics_store, "ARQUIVO_ANTIGO", antigo)
    monkeypatch.setattr(holyrics_store, "_importou_antigo", False)
    holyrics_store.save_config({"host": "localhost", "port": 8091, "token": ""})
    assert holyrics_store.load_config() == {"host": "pc-som", "port": 8091, "token": "velho"}


def test_sem_codigo_de_debug_esquecido():
    from pathlib import Path

    raiz = Path(__file__).resolve().parents[1] / "app"
    for arq in [*raiz.rglob("*.py"), *raiz.rglob("*.js"), *raiz.rglob("*.html")]:
        texto = arq.read_text(encoding="utf-8")
        assert "470fcb" not in texto and "127.0.0.1:7245" not in texto, arq
