"""Configuracao do Holyrics (host, porta e token), guardada no banco.

Ate a 0.8.0 ficava em ``holyrics_config.json`` na pasta de trabalho. No exe essa
pasta e a ``_MEIPASS`` do PyInstaller, apagada ao fechar o programa, entao a
configuracao sumia a cada reinicio. Agora fica na tabela ``holyrics_config``,
junto do resto. Se o banco ainda nao tem token e o arquivo antigo existe, ele e
importado uma vez.
"""

import json
from pathlib import Path

from app.models.holyrics_config import HolyricsConfig
from app.repositories.holyrics_config_repository import HolyricsConfigRepository

# Arquivo da versao antiga (caminho relativo a pasta de trabalho).
ARQUIVO_ANTIGO = Path("holyrics_config.json")

_importou_antigo = False


def _importar_arquivo_antigo(repo: HolyricsConfigRepository) -> None:
    """Copia a config do JSON antigo para o banco, se o banco ainda nao tem token."""
    global _importou_antigo
    if _importou_antigo:
        return
    _importou_antigo = True
    try:
        if repo.get().token or not ARQUIVO_ANTIGO.exists():
            return
        dados = json.loads(ARQUIVO_ANTIGO.read_text(encoding="utf-8") or "{}")
        if not dados.get("token"):
            return
        repo.save(
            HolyricsConfig(
                host=str(dados.get("host") or "localhost"),
                port=int(dados.get("port") or 8091),
                token=str(dados["token"]),
            )
        )
        print("[holyrics] configuracao importada do holyrics_config.json antigo")
    except Exception as exc:  # noqa: BLE001 - arquivo antigo corrompido nao pode derrubar o app
        print(f"[holyrics] nao deu para importar o holyrics_config.json antigo: {exc}")


def load_config() -> dict:
    """Retorna ``{"host", "port", "token"}`` da configuracao salva."""
    repo = HolyricsConfigRepository()
    _importar_arquivo_antigo(repo)
    cfg = repo.get()
    return {"host": cfg.host, "port": cfg.port, "token": cfg.token}


def save_config(data: dict) -> dict:
    """Salva host, porta e token e devolve o que ficou gravado."""
    cfg = HolyricsConfigRepository().save(
        HolyricsConfig(
            host=str(data.get("host") or "localhost"),
            port=int(data.get("port") or 8091),
            token=str(data.get("token") or ""),
        )
    )
    return {"host": cfg.host, "port": cfg.port, "token": cfg.token}


def is_configured() -> bool:
    """Indica se ha token salvo (o minimo para a API do Holyrics responder)."""
    return bool(load_config()["token"])
