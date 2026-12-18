"""Janela "OBS e Holyrics" do launcher e reconexao do OBS quando a senha muda."""

import asyncio
import json
import os

import pytest

from app.database import init_database
from app.models.obs_config import ObsConfig
from app.repositories.obs_config_repository import ObsConfigRepository
from app.services.obs_service import OBSService


class ClienteFalso:
    ws = object()

    async def disconnect(self):
        pass


def test_obs_reconecta_quando_a_config_muda(monkeypatch):
    init_database()
    repo = ObsConfigRepository()
    repo.save(ObsConfig(host="localhost", port=4455, password="antiga"))
    servico = OBSService()
    conexoes = []

    async def conectar_falso():
        conexoes.append(repo.get().password)
        servico._client = ClienteFalso()
        servico._config_usada = servico._chave_config(repo.get())

    monkeypatch.setattr(servico, "_connect", conectar_falso)
    monkeypatch.setattr(servico, "_client", None)

    asyncio.run(servico.ensure_connected())
    asyncio.run(servico.ensure_connected())  # nada mudou: reaproveita
    assert conexoes == ["antiga"]

    repo.save(ObsConfig(host="localhost", port=4455, password="nova"))
    asyncio.run(servico.ensure_connected())
    assert conexoes == ["antiga", "nova"]
    servico._client = None


def _gravar_config_obs(pasta, dados):
    arq = pasta / "obs-studio" / "plugin_config" / "obs-websocket" / "config.json"
    arq.parent.mkdir(parents=True)
    arq.write_text(json.dumps(dados), encoding="utf-8")


def test_le_config_do_obs_local(tmp_path, monkeypatch):
    from launcher.conexoes_dialog import config_do_obs_local

    monkeypatch.setenv("APPDATA", str(tmp_path))
    assert config_do_obs_local() is None

    _gravar_config_obs(tmp_path, {"server_port": 4460, "server_password": "abc",
                                  "auth_required": True, "server_enabled": True})
    assert config_do_obs_local() == {"port": 4460, "password": "abc", "ativo": True}


def test_sem_autenticacao_no_obs_a_senha_vai_vazia(tmp_path, monkeypatch):
    from launcher.conexoes_dialog import config_do_obs_local

    monkeypatch.setenv("APPDATA", str(tmp_path))
    _gravar_config_obs(tmp_path, {"server_port": 4455, "server_password": "abc",
                                  "auth_required": False, "server_enabled": False})
    assert config_do_obs_local() == {"port": 4455, "password": "", "ativo": False}


@pytest.fixture()
def app_qt():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


def test_janela_salva_obs_e_holyrics(app_qt):
    from app.core.holyrics_store import load_config
    from launcher.conexoes_dialog import ConexoesDialog

    dlg = ConexoesDialog()
    dlg.obs_porta.setValue(4456)
    dlg.obs_senha.setText(" segredo ")
    dlg.holy_host.setText("192.168.0.10")
    dlg.holy_porta.setValue(8092)
    dlg.holy_token.setText(" tok123 ")
    dlg._salvar()

    assert dlg.result() == dlg.DialogCode.Accepted
    obs = ObsConfigRepository().get()
    assert (obs.port, obs.password) == (4456, "segredo")
    assert load_config() == {"host": "192.168.0.10", "port": 8092, "token": "tok123"}

    # Abrindo de novo, os campos vem preenchidos com o que ficou salvo.
    dlg2 = ConexoesDialog()
    assert dlg2.obs_senha.text() == "segredo"
    assert dlg2.holy_token.text() == "tok123"
