"""Persistencia do culto: configuracoes em JSON, historico de lives e roteiro."""

from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from app.database import get_connection
from app.repositories.app_settings_repository import AppSettingsRepository


def ler_json(chave: str, padrao: dict) -> dict:
    """Le uma config JSON de ``app_settings``, completando com os valores padrao."""
    bruto = AppSettingsRepository().get(chave)
    try:
        salvo = json.loads(bruto) if bruto else {}
    except ValueError:
        salvo = {}
    if not isinstance(salvo, dict):
        salvo = {}
    return {**padrao, **{k: v for k, v in salvo.items() if k in padrao}}


def gravar_json(chave: str, padrao: dict, valores: dict) -> dict:
    """Grava so as chaves conhecidas (as de ``padrao``) e devolve a config final."""
    atual = ler_json(chave, padrao)
    atual.update({k: v for k, v in valores.items() if k in padrao})
    AppSettingsRepository().set(chave, json.dumps(atual, ensure_ascii=False))
    return atual


def _agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


class LivesRepository:
    """Historico das transmissoes."""

    def abrir(self) -> int:
        with get_connection() as conn:
            cur = conn.execute("INSERT INTO lives (inicio) VALUES (?)", (_agora(),))
            return int(cur.lastrowid)

    def atualizar(self, live_id: int, duracao_s: int, perdidos: int, total: int) -> None:
        with get_connection() as conn:
            conn.execute(
                "UPDATE lives SET duracao_s = ?, quadros_perdidos = ?, quadros_total = ? WHERE id = ?",
                (duracao_s, perdidos, total, live_id),
            )

    def encerrar(self, live_id: int) -> None:
        with get_connection() as conn:
            conn.execute("UPDATE lives SET fim = ? WHERE id = ?", (_agora(), live_id))

    def fechar_abertas(self) -> None:
        """Marca como encerradas lives que ficaram abertas (programa fechado no meio)."""
        with get_connection() as conn:
            conn.execute("UPDATE lives SET fim = ? WHERE fim IS NULL", (_agora(),))

    def ultimas(self, limite: int = 10) -> list[dict[str, Any]]:
        with get_connection() as conn:
            linhas = conn.execute(
                "SELECT * FROM lives ORDER BY id DESC LIMIT ?", (limite,)
            ).fetchall()
        return [dict(l) for l in linhas]


class RoteiroRepository:
    """Itens do roteiro do culto, em ordem."""

    def listar(self) -> list[dict[str, Any]]:
        with get_connection() as conn:
            linhas = conn.execute(
                "SELECT * FROM roteiro_itens ORDER BY posicao, id"
            ).fetchall()
        return [
            {"id": l["id"], "tipo": l["tipo"], "titulo": l["titulo"], "dados": json.loads(l["dados"] or "{}")}
            for l in linhas
        ]

    def adicionar(self, tipo: str, titulo: str, dados: dict) -> dict[str, Any]:
        with get_connection() as conn:
            prox = conn.execute(
                "SELECT COALESCE(MAX(posicao), 0) + 1 FROM roteiro_itens"
            ).fetchone()[0]
            cur = conn.execute(
                "INSERT INTO roteiro_itens (posicao, tipo, titulo, dados) VALUES (?, ?, ?, ?)",
                (prox, tipo, titulo, json.dumps(dados, ensure_ascii=False)),
            )
            novo_id = int(cur.lastrowid)
        return {"id": novo_id, "tipo": tipo, "titulo": titulo, "dados": dados}

    def remover(self, item_id: int) -> bool:
        with get_connection() as conn:
            cur = conn.execute("DELETE FROM roteiro_itens WHERE id = ?", (item_id,))
            return cur.rowcount > 0

    def limpar(self) -> None:
        with get_connection() as conn:
            conn.execute("DELETE FROM roteiro_itens")

    def mover(self, item_id: int, direcao: int) -> bool:
        """Troca o item de lugar com o vizinho (direcao -1 = sobe, 1 = desce)."""
        itens = self.listar()
        ids = [i["id"] for i in itens]
        if item_id not in ids:
            return False
        i = ids.index(item_id)
        j = i + (1 if direcao > 0 else -1)
        if not 0 <= j < len(ids):
            return True
        ids[i], ids[j] = ids[j], ids[i]
        with get_connection() as conn:
            for pos, iid in enumerate(ids, start=1):
                conn.execute("UPDATE roteiro_itens SET posicao = ? WHERE id = ?", (pos, iid))
        return True
