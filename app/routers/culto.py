"""Rotas do culto: automacao de cenas, botoes de comecar/encerrar, historico de
lives, roteiro, link da tela de palco e programas do PC."""

import secrets

from fastapi import APIRouter, Body, Depends, HTTPException

from app.core.dependencies import get_current_user
from app.repositories.app_settings_repository import AppSettingsRepository
from app.repositories.culto_repository import LivesRepository, RoteiroRepository
from app.services import culto_service
from app.services.obs_service import OBSConnectionError

router = APIRouter(
    prefix="/api/culto",
    tags=["culto"],
    dependencies=[Depends(get_current_user)],
)

PALCO_CHAVE = "palco_chave"


def chave_do_palco() -> str:
    """Chave do link da tela de palco (criada na primeira vez)."""
    repo = AppSettingsRepository()
    chave = repo.get(PALCO_CHAVE)
    if not chave:
        chave = secrets.token_urlsafe(12)
        repo.set(PALCO_CHAVE, chave)
    return chave


# ---------------------------------------------------------------- automacao


@router.get("/automacao")
def ler_automacao() -> dict:
    return culto_service.ler_automacao()


@router.put("/automacao")
def gravar_automacao(valores: dict = Body(...)) -> dict:
    return culto_service.gravar_automacao(valores)


# ---------------------------------------------------------------- comecar / encerrar


@router.get("/botoes")
def ler_botoes() -> dict:
    return culto_service.ler_botoes()


@router.put("/botoes")
def gravar_botoes(valores: dict = Body(...)) -> dict:
    return culto_service.gravar_botoes(valores)


@router.post("/comecar")
async def comecar() -> dict:
    try:
        return {"feito": await culto_service.comecar_culto()}
    except OBSConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/encerrar")
async def encerrar() -> dict:
    try:
        return {"feito": await culto_service.encerrar_culto()}
    except OBSConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/lives")
def ultimas_lives() -> list[dict]:
    return LivesRepository().ultimas(10)


# ---------------------------------------------------------------- roteiro

_TIPOS_ROTEIRO = {"musica", "versiculo"}


@router.get("/roteiro")
def listar_roteiro() -> list[dict]:
    return RoteiroRepository().listar()


@router.post("/roteiro")
def adicionar_ao_roteiro(item: dict = Body(...)) -> dict:
    tipo = item.get("tipo")
    titulo = str(item.get("titulo") or "").strip()
    dados = item.get("dados") or {}
    if tipo not in _TIPOS_ROTEIRO or not titulo or not isinstance(dados, dict):
        raise HTTPException(status_code=400, detail="Item do roteiro invalido.")
    return RoteiroRepository().adicionar(tipo, titulo[:200], dados)


@router.post("/roteiro/{item_id}/mover")
def mover_no_roteiro(item_id: int, direcao: int) -> list[dict]:
    repo = RoteiroRepository()
    if not repo.mover(item_id, direcao):
        raise HTTPException(status_code=404, detail="Item nao encontrado.")
    return repo.listar()


@router.delete("/roteiro/{item_id}")
def remover_do_roteiro(item_id: int) -> list[dict]:
    repo = RoteiroRepository()
    repo.remover(item_id)
    return repo.listar()


@router.delete("/roteiro")
def limpar_roteiro() -> list[dict]:
    RoteiroRepository().limpar()
    return []


# ---------------------------------------------------------------- palco


@router.get("/palco")
def link_do_palco() -> dict:
    return {"caminho": f"/palco?k={chave_do_palco()}"}


@router.post("/palco/nova-chave")
def nova_chave_do_palco() -> dict:
    AppSettingsRepository().set(PALCO_CHAVE, secrets.token_urlsafe(12))
    return {"caminho": f"/palco?k={chave_do_palco()}"}


# ---------------------------------------------------------------- programas


@router.get("/programas")
def ler_programas() -> list[dict]:
    return culto_service.ler_programas()


@router.put("/programas")
def gravar_programas(lista: list[dict] = Body(...)) -> list[dict]:
    try:
        return culto_service.gravar_programas(lista)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/programas/abrir")
def abrir_programas(indice: int | None = None) -> dict:
    return {"abertos": culto_service.abrir_programas(indice)}
