"""Configuracao da aplicacao via Pydantic Settings.

Centraliza todas as variaveis de ambiente em um unico ponto, com tipos
explicitos e valores padrao seguros para desenvolvimento. Em producao,
sobrescreva via ``.env`` ou variaveis de ambiente reais.
"""

import os
import secrets
import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _frozen_db_path() -> Path:
    """Em frozen mode, redireciona o SQLite pra %LOCALAPPDATA%.

    A pasta ``_MEIPASS`` do PyInstaller e apagada quando o exe fecha,
    entao gravar o banco la perderia dados a cada execucao.
    """
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    # A pasta continua com o nome antigo de proposito: e onde estao o banco e a
    # chave de quem ja usa. Trocar faria quem atualiza perder tudo.
    return Path(base) / "MediaAutomationServer" / "data" / "app.db"


class Settings(BaseSettings):
    """Configuracoes carregadas de variaveis de ambiente e do arquivo .env.

    Adicione novas configuracoes aqui e elas estarao disponiveis em todo o
    projeto via ``get_settings()``.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # ------- Servidor HTTP -------
    app_name: str = "Painel da Mídia"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # ------- Seguranca -------
    secret_key: str = "change-me"
    access_token_expire_minutes: int = 720
    algorithm: str = "HS256"

    # ------- Banco de dados -------
    database_path: str = "./data/app.db"

    # ------- Usuario padrao (criado se a tabela estiver vazia) -------
    default_user: str = "midiadm"
    default_password: str = "123321"

    # ------- OBS WebSocket (configurado em fases futuras) -------
    obs_host: str = "localhost"
    obs_port: int = 4455
    obs_password: str = ""

    @property
    def database_file(self) -> Path:
        """Caminho absoluto do SQLite, com fallback p/ %LOCALAPPDATA% em frozen.

        Em modo dev usa o ``database_path`` (default ``./data/app.db``).
        Em modo frozen (PyInstaller exe) e ``database_path`` nao foi
        sobrescrito via env, redireciona pra ``%LOCALAPPDATA%`` pra
        nao perder dados (``_MEIPASS`` e apagado ao fechar o exe).
        """
        if getattr(sys, "frozen", False) and self.database_path == "./data/app.db":
            path = _frozen_db_path()
        else:
            path = Path(self.database_path).resolve()
        path.parent.mkdir(parents=True, exist_ok=True)
        return path


# Chaves que nunca podem assinar o login: com elas qualquer pessoa na rede
# consegue forjar uma sessao (o exe nao leva o .env, entao caia no padrao).
_CHAVES_INSEGURAS = {"", "change-me"}


def _chave_persistida(pasta: Path) -> str:
    """Le (ou cria na primeira vez) uma chave aleatoria guardada em ``pasta``.

    Fica junto do banco, entao sobrevive a atualizacoes do programa e cada
    computador tem a sua.
    """
    arquivo = pasta / "secret.key"
    try:
        chave = arquivo.read_text(encoding="utf-8").strip()
        if len(chave) >= 32:
            return chave
    except OSError:
        pass
    chave = secrets.token_urlsafe(48)
    arquivo.write_text(chave, encoding="utf-8")
    return chave


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Retorna uma instancia unica e cacheada de ``Settings``.

    O ``lru_cache`` garante que o arquivo .env seja lido apenas uma vez por
    processo, evitando IO redundante em cada dependencia injetada.

    Returns:
        Instancia singleton de Settings.
    """
    settings = Settings()
    if settings.secret_key in _CHAVES_INSEGURAS:
        settings.secret_key = _chave_persistida(settings.database_file.parent)
    return settings
