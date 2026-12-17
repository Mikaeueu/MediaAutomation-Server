"""Automacoes do culto.

* ``Monitor``: tarefa em segundo plano que
    - troca a cena do OBS quando o Holyrics projeta Biblia ou letra e volta
      para a camera depois de alguns segundos sem nada no telao;
    - guarda o historico de cada live (duracao e quadros perdidos).
* ``comecar_culto`` / ``encerrar_culto``: um toque faz varias coisas.
* ``abrir_programas``: abre no PC os programas usados no culto.
"""

from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path
from typing import Any

from app.repositories.culto_repository import LivesRepository, gravar_json, ler_json
from app.services.holyrics_service import HolyricsService
from app.services.obs_service import OBSConnectionError, OBSService

# ---------------------------------------------------------------- configs

AUTOMACAO_CHAVE = "automacao"
AUTOMACAO_PADRAO: dict[str, Any] = {
    "ativo": False,
    "cena_camera": "",
    "cena_biblia": "",
    "cena_letras": "",
    "segundos": 10,
}

CULTO_CHAVE = "culto_botoes"
CULTO_PADRAO: dict[str, Any] = {
    "inicio_cena": "",
    "inicio_live": True,
    "inicio_gravar": True,
    "fim_cena": "",
    "fim_live": True,
    "fim_gravar": True,
}

PROGRAMAS_CHAVE = "programas"
PROGRAMAS_PADRAO: dict[str, Any] = {"lista": []}


def ler_automacao() -> dict:
    return ler_json(AUTOMACAO_CHAVE, AUTOMACAO_PADRAO)


def gravar_automacao(valores: dict) -> dict:
    if "segundos" in valores:
        valores = {**valores, "segundos": max(3, min(120, int(valores["segundos"] or 10)))}
    return gravar_json(AUTOMACAO_CHAVE, AUTOMACAO_PADRAO, valores)


# ---------------------------------------------------------------- monitor

# Tipos do Holyrics que contam como "Biblia" e como "letra".
_TIPOS_BIBLIA = {"verse"}
_TIPOS_LETRAS = {"song", "text"}
# Slides que, na pratica, deixam o telao vazio.
_SLIDES_VAZIOS = {"blank", "black", "wallpaper", "final_slide"}


def classificar(apresentacao: dict | None) -> str | None:
    """Diz o que esta no telao: ``"biblia"``, ``"letras"`` ou ``None`` (nada)."""
    if not apresentacao:
        return None
    if apresentacao.get("slide_type") in _SLIDES_VAZIOS:
        return None
    tipo = apresentacao.get("type")
    if tipo in _TIPOS_BIBLIA:
        return "biblia"
    if tipo in _TIPOS_LETRAS:
        return "letras"
    return None


class Monitor:
    """Laco de 1 segundo que cuida da troca automatica e do historico de lives."""

    def __init__(self, obs: OBSService | None = None) -> None:
        self._obs = obs or OBSService()
        self._ultimo_tipo: str | None = None
        self._vazio_desde: float | None = None
        self._ja_voltou = False
        self._live_id: int | None = None
        self._tique = 0

    async def rodar(self) -> None:
        LivesRepository().fechar_abertas()
        while True:
            try:
                await self.passo_automacao(time.monotonic())
                self._tique += 1
                if self._tique % 5 == 0:
                    await self.passo_lives()
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 - o monitor nunca pode morrer
                print(f"[monitor] erro: {type(exc).__name__}: {exc}", flush=True)
            await asyncio.sleep(1)

    # -------- troca automatica de cena

    async def passo_automacao(self, agora: float, apresentacao: Any = ...) -> str | None:
        """Um passo da troca automatica. Devolve a cena trocada, se trocou.

        ``apresentacao`` pode ser passada nos testes; senao, pergunta ao Holyrics.
        """
        cfg = ler_automacao()
        if not cfg["ativo"]:
            self._ultimo_tipo, self._vazio_desde, self._ja_voltou = None, None, False
            return None
        if apresentacao is ...:
            try:
                apresentacao = await HolyricsService().current_presentation()
            except Exception:  # noqa: BLE001 - Holyrics fechado: nao mexe em nada
                return None
        tipo = classificar(apresentacao)
        trocou: str | None = None

        if tipo is not None:
            self._vazio_desde, self._ja_voltou = None, False
            # So troca quando o conteudo muda, para o operador poder escolher
            # outra cena no meio de um louvor sem o programa "brigar" com ele.
            if tipo != self._ultimo_tipo:
                cena = cfg["cena_biblia"] if tipo == "biblia" else cfg["cena_letras"]
                trocou = await self._trocar(cena)
        else:
            if self._vazio_desde is None:
                self._vazio_desde = agora
            elif not self._ja_voltou and agora - self._vazio_desde >= cfg["segundos"]:
                self._ja_voltou = True
                automaticas = {cfg["cena_biblia"], cfg["cena_letras"]} - {""}
                atual = await self._cena_atual()
                # Volta so se a cena no ar e uma das que a automacao colocou.
                if atual in automaticas:
                    trocou = await self._trocar(cfg["cena_camera"])
        self._ultimo_tipo = tipo
        return trocou

    async def _cena_atual(self) -> str | None:
        try:
            return await self._obs.current_scene()
        except OBSConnectionError:
            return None

    async def _trocar(self, cena: str) -> str | None:
        if not cena:
            return None
        try:
            if await self._obs.current_scene() == cena:
                return None
            await self._obs.switch_scene(cena)
            return cena
        except OBSConnectionError:
            return None

    # -------- historico das lives

    async def passo_lives(self) -> None:
        if not self._obs.is_connected:
            return
        try:
            st = await self._obs.call("GetStreamStatus")
        except OBSConnectionError:
            return
        repo = LivesRepository()
        ativo = bool(st.get("outputActive"))
        if ativo and self._live_id is None:
            self._live_id = repo.abrir()
        if self._live_id is None:
            return
        if ativo:
            repo.atualizar(
                self._live_id,
                int((st.get("outputDuration") or 0) / 1000),
                int(st.get("outputSkippedFrames") or 0),
                int(st.get("outputTotalFrames") or 0),
            )
        else:
            # Parada: o OBS zera os numeros, entao fica a ultima leitura.
            repo.encerrar(self._live_id)
            self._live_id = None


# ---------------------------------------------------------------- botoes do culto


def ler_botoes() -> dict:
    return ler_json(CULTO_CHAVE, CULTO_PADRAO)


def gravar_botoes(valores: dict) -> dict:
    return gravar_json(CULTO_CHAVE, CULTO_PADRAO, valores)


async def comecar_culto(obs: OBSService | None = None) -> list[str]:
    """Poe a cena de abertura, inicia a live e a gravacao. Devolve o que fez."""
    obs = obs or OBSService()
    cfg = ler_botoes()
    feito: list[str] = []
    if cfg["inicio_cena"]:
        await obs.switch_scene(cfg["inicio_cena"])
        feito.append(f"cena {cfg['inicio_cena']}")
    if cfg["inicio_live"]:
        await obs.start_stream()
        feito.append("live iniciada")
    if cfg["inicio_gravar"]:
        await obs.start_recording()
        feito.append("gravacao iniciada")
    return feito


async def encerrar_culto(obs: OBSService | None = None) -> list[str]:
    """Poe a cena de encerramento, para a live e a gravacao. Devolve o que fez."""
    obs = obs or OBSService()
    cfg = ler_botoes()
    feito: list[str] = []
    if cfg["fim_cena"]:
        await obs.switch_scene(cfg["fim_cena"])
        feito.append(f"cena {cfg['fim_cena']}")
    if cfg["fim_live"]:
        await obs.stop_stream()
        feito.append("live encerrada")
    if cfg["fim_gravar"]:
        await obs.stop_recording()
        feito.append("gravacao parada")
    return feito


# ---------------------------------------------------------------- programas


def ler_programas() -> list[dict]:
    lista = ler_json(PROGRAMAS_CHAVE, PROGRAMAS_PADRAO)["lista"]
    return [p for p in lista if isinstance(p, dict) and p.get("caminho")]


def gravar_programas(lista: list[dict]) -> list[dict]:
    """Guarda a lista. So aceita arquivos que existem neste PC."""
    limpa: list[dict] = []
    for item in lista:
        caminho = str(item.get("caminho") or "").strip().strip('"')
        if not caminho:
            continue
        if not Path(caminho).is_file():
            raise ValueError(f"Arquivo nao encontrado neste PC: {caminho}")
        nome = str(item.get("nome") or "").strip() or Path(caminho).stem
        limpa.append({"nome": nome, "caminho": caminho})
    gravar_json(PROGRAMAS_CHAVE, PROGRAMAS_PADRAO, {"lista": limpa})
    return limpa


def abrir_programas(indice: int | None = None) -> list[str]:
    """Abre todos os programas da lista (ou so um). Devolve os que abriram."""
    lista = ler_programas()
    if indice is not None:
        lista = lista[indice : indice + 1]
    abertos: list[str] = []
    for p in lista:
        try:
            os.startfile(p["caminho"])  # type: ignore[attr-defined]  # so Windows
            abertos.append(p["nome"])
        except OSError as exc:
            print(f"[programas] nao abriu {p['caminho']}: {exc}", flush=True)
    return abertos
