"""Testes do updater (Releases do GitHub), sem acessar a rede."""

import pytest

from launcher import updater


class _Resp:
    def __init__(self, status, dados=None):
        self.status_code = status
        self._dados = dados or {}

    def json(self):
        return self._dados


def _release(tag, body="", assets=None):
    return {"tag_name": tag, "body": body, "html_url": "https://github.com/x/releases/tag/" + tag,
            "assets": assets if assets is not None else [
                {"name": f"PainelDaMidia-Setup-{tag.lstrip('v')}.exe",
                 "browser_download_url": f"https://github.com/x/download/{tag}/setup.exe"}]}


@pytest.fixture()
def responde(monkeypatch):
    def _faz(resp):
        monkeypatch.setattr(updater.requests, "get", lambda *a, **k: resp)
    return _faz


def test_versao_nova(responde, monkeypatch):
    monkeypatch.setattr(updater, "__version__", "0.7.20")
    responde(_Resp(200, _release("v0.8.0", "Novidades\n[obrigatoria]")))
    r = updater.check_for_updates()
    assert r["version"] == "0.8.0"
    assert r["download_url"].endswith("setup.exe")
    assert r["mandatory"] is True
    assert r["release_notes"] == "Novidades"


def test_ja_atualizado(responde, monkeypatch):
    monkeypatch.setattr(updater, "__version__", "0.8.0")
    responde(_Resp(200, _release("v0.8.0")))
    assert updater.check_for_updates() is None


def test_0_7_20_menor_que_0_8_0():
    assert updater._parse_version("0.7.20") < updater._parse_version("v0.8.0")
    assert updater._parse_version("0.10.0") > updater._parse_version("0.9.9")


def test_sem_instalador_abre_a_pagina(responde, monkeypatch):
    monkeypatch.setattr(updater, "__version__", "0.7.20")
    responde(_Resp(200, _release("v0.8.0", assets=[])))
    assert "releases/tag" in updater.check_for_updates()["download_url"]


def test_sem_release_ainda(responde):
    responde(_Resp(404))
    assert updater.check_for_updates() is None


def test_erro_do_github(responde):
    responde(_Resp(500))
    with pytest.raises(updater.UpdateError):
        updater.check_for_updates()


def test_sem_internet(monkeypatch):
    def _cai(*a, **k):
        raise updater.requests.ConnectionError("sem rede")
    monkeypatch.setattr(updater.requests, "get", _cai)
    with pytest.raises(updater.UpdateError):
        updater.check_for_updates()


def test_autostart_liga_o_servidor(monkeypatch):
    """A entrada do autostart leva o argumento que liga o servidor sozinho."""
    from launcher import autostart

    gravado = {}

    class _Chave:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class _Reg:
        HKEY_CURRENT_USER = 0
        KEY_SET_VALUE = 0
        REG_SZ = 1

        @staticmethod
        def OpenKey(*a):  # noqa: N802
            return _Chave()

        @staticmethod
        def SetValueEx(_k, nome, _r, _t, valor):  # noqa: N802
            gravado[nome] = valor

    monkeypatch.setitem(__import__("sys").modules, "winreg", _Reg)
    monkeypatch.setattr(autostart.sys, "platform", "win32")
    assert autostart.enable(r"C:\Program Files\MAS\PainelDaMidia.exe")
    assert gravado["PainelDaMidia"] == (
        '"C:\Program Files\MAS\PainelDaMidia.exe" --iniciar-servidor'
    )


def test_autostart_troca_entrada_do_nome_antigo(monkeypatch):
    """Ate a 0.9.2 a entrada se chamava MediaAutomationServer e apontava para o exe antigo."""
    from launcher import autostart

    registro = {"MediaAutomationServer": r'"C:\Program Files\MAS\MediaAutomationServer.exe" --iniciar-servidor'}

    class _Chave:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    class _Reg:
        HKEY_CURRENT_USER = 0
        KEY_SET_VALUE = 2
        KEY_QUERY_VALUE = 1
        REG_SZ = 1

        @staticmethod
        def OpenKey(*a):  # noqa: N802
            return _Chave()

        @staticmethod
        def QueryValueEx(_k, nome):  # noqa: N802
            if nome not in registro:
                raise FileNotFoundError(nome)
            return registro[nome], 1

        @staticmethod
        def DeleteValue(_k, nome):  # noqa: N802
            del registro[nome]

        @staticmethod
        def SetValueEx(_k, nome, _r, _t, valor):  # noqa: N802
            registro[nome] = valor

    monkeypatch.setitem(__import__("sys").modules, "winreg", _Reg)
    monkeypatch.setattr(autostart.sys, "platform", "win32")

    assert autostart.migrar_nome_antigo(r"C:\Program Files\MAS\PainelDaMidia.exe")
    assert registro == {"PainelDaMidia": r'"C:\Program Files\MAS\PainelDaMidia.exe" --iniciar-servidor'}
    # Sem entrada antiga, nao liga o autostart por conta propria.
    registro.clear()
    assert not autostart.migrar_nome_antigo(r"C:\x\PainelDaMidia.exe")
    assert registro == {}
