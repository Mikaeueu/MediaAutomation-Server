"""Testes do servidor web (login, protecao das rotas, chave de sessao)."""

import jwt
import pytest

from app.config import get_settings
from app.core.security import create_access_token, decode_access_token


def test_chave_padrao_nunca_assina_o_login(pasta_dados):
    chave = get_settings().secret_key
    assert chave not in ("", "change-me")
    assert len(chave) >= 32
    assert (pasta_dados / "secret.key").read_text(encoding="utf-8").strip() == chave


def test_token_forjado_com_change_me_e_recusado():
    forjado = jwt.encode({"sub": "midiadm"}, "change-me", algorithm="HS256")
    assert decode_access_token(forjado) is None


def test_token_valido_ida_e_volta():
    assert decode_access_token(create_access_token("midiadm"))["sub"] == "midiadm"


def test_pagina_sem_login_vai_para_o_login(cliente):
    r = cliente.get("/", follow_redirects=False)
    assert r.status_code in (302, 307)
    assert r.headers["location"].endswith("/login")
    assert cliente.get("/login").status_code == 200


def test_login_errado(cliente):
    r = cliente.post("/api/auth/login", json={"username": "midiadm", "password": "errada"})
    assert r.status_code == 401


@pytest.mark.parametrize(
    "rota",
    ["/api/obs/status", "/api/holyrics/config", "/api/shutdown/", "/api/network/info",
     "/api/service-types/", "/api/live/suggestion", "/api/live/generate/1"],
)
def test_apis_exigem_login(cliente, rota):
    assert cliente.get(rota).status_code in (401, 405)
    assert cliente.post(rota, json={}).status_code in (401, 405)


def test_paineis_abrem_logado(logado):
    assert logado.get("/").status_code == 200
    assert logado.get("/mobile").status_code == 200
    assert logado.get("/api/network/info").status_code == 200


def test_logout_apaga_o_cookie(logado):
    assert logado.post("/api/auth/logout").status_code == 204
    assert logado.get("/", follow_redirects=False).status_code in (302, 307)
