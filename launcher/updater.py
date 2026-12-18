"""Verificacao de atualizacoes pelas Releases do GitHub.

Ate a 0.7.20 a versao mais nova vinha de uma tabela no Supabase, com o
instalador no Google Drive. Esse projeto do Supabase deixou de existir (em
nov/2026 o endereco nem resolve mais), entao o botao "Verificar atualizacao"
so dava erro. Agora a fonte e a release mais recente do repositorio publico
``Mikaeueu/MediaAutomation-Server``:

    - tag da release      -> versao (``v0.8.0`` ou ``0.8.0``)
    - instalador anexado  -> ``PainelDaMidia-Setup-X.Y.Z.exe`` (ate a 0.9.2,
      ``MediaAutomationServer-Setup-X.Y.Z.exe``: basta ter "setup" e ".exe" no nome)
    - texto da release    -> notas mostradas ao usuario
    - "[obrigatoria]" no texto marca a atualizacao como obrigatoria

Nao precisa de chave nenhuma: a API de releases de repositorio publico e aberta.
"""

from __future__ import annotations

import os
import re

import requests

from launcher.version import __version__

REPO = os.environ.get("MAS_UPDATE_REPO", "Mikaeueu/MediaAutomation-Server")
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
PAGINA_RELEASES = f"https://github.com/{REPO}/releases/latest"


class UpdateError(RuntimeError):
    """Erro generico do updater."""


def _parse_version(v: str) -> tuple[int, ...]:
    """Converte 'v1.2.3' ou '1.2.3' em (1, 2, 3) para comparacao tupla."""
    parts = re.split(r"[.\-+]", (v or "0").strip().lstrip("vV"))
    out: list[int] = []
    for p in parts:
        if p.isdigit():
            out.append(int(p))
        else:
            break
    return tuple(out) if out else (0,)


def _instalador(release: dict) -> str:
    """URL de download do instalador anexado a release (ou a pagina dela)."""
    for asset in release.get("assets") or []:
        nome = (asset.get("name") or "").lower()
        if nome.endswith(".exe") and "setup" in nome:
            return asset.get("browser_download_url") or ""
    return release.get("html_url") or PAGINA_RELEASES


def check_for_updates(timeout: float = 10) -> dict | None:
    """Consulta a release mais recente no GitHub.

    Returns:
        Dict com ``version``, ``download_url``, ``release_notes`` e
        ``mandatory`` se a release for mais nova que a versao local;
        ``None`` se ja esta atualizado (ou se ainda nao ha release).

    Raises:
        UpdateError: Se nao der para consultar o GitHub.
    """
    try:
        response = requests.get(
            API_URL,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": f"PainelDaMidia/{__version__}",
            },
            timeout=timeout,
        )
    except requests.RequestException as exc:
        raise UpdateError(
            f"Nao consegui consultar as atualizacoes (sem internet?): {exc}"
        ) from exc
    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise UpdateError(
            f"O GitHub respondeu {response.status_code} ao procurar atualizacoes."
        )

    release = response.json()
    remota = release.get("tag_name") or release.get("name") or ""
    if _parse_version(remota) <= _parse_version(__version__):
        return None
    notas = (release.get("body") or "").strip()
    return {
        "version": remota.lstrip("vV"),
        "download_url": _instalador(release),
        "release_notes": notas.replace("[obrigatoria]", "").strip(),
        "mandatory": "[obrigatoria]" in notas.lower(),
    }
