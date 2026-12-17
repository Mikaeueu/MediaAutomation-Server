"""Rotas de paginas HTML (desktop, mobile, login e palco)."""

import secrets

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from launcher.version import __version__

from app.core.dependencies import get_current_user_optional
from app.services.network_service import NetworkService


router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory="app/templates")
# Versao no link do JS/CSS: o celular baixa o arquivo novo a cada versao.
templates.env.globals["versao"] = __version__

# Workaround: desabilita o cache interno do Jinja2.
# Python 3.14 (pre-release) causa um TypeError no cache LRU do Jinja2
# ("cannot use 'tuple' as a dict key"). Para o tamanho deste app, o
# impacto de re-parsear templates a cada request e desprezivel.
templates.env.cache = None


def _network_info() -> dict:
    """Helper que retorna info de rede para injetar nos templates.

    Returns:
        Dicionario com ip, hostname, port, desktop_url, mobile_url.
    """
    return NetworkService().get_info()


@router.get("/", response_class=HTMLResponse)
def desktop_home(
    request: Request,
    username: str | None = Depends(get_current_user_optional),
) -> HTMLResponse:
    """Renderiza o painel completo (desktop) ou redireciona para o login.

    A info de rede e calculada server-side e injetada no template para que
    a URL mobile apareca imediatamente, sem depender de JS.

    Args:
        request: Request atual.
        username: Username do usuario autenticado, se houver.

    Returns:
        Resposta HTML do painel ou redirect para ``/login``.
    """
    if not username:
        return RedirectResponse(url="/login")
    return templates.TemplateResponse(
        request=request,
        name="desktop.html",
        context={"username": username, "network": _network_info()},
    )


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request) -> HTMLResponse:
    """Renderiza a tela de login.

    Args:
        request: Request atual.

    Returns:
        Resposta HTML do formulario de login.
    """
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={},
    )


@router.get("/mobile", response_class=HTMLResponse)
def mobile_home(
    request: Request,
    username: str | None = Depends(get_current_user_optional),
) -> HTMLResponse:
    """Renderiza o painel mobile, ou redireciona para o login.

    Pre-carrega tipos de culto e info de rede via SSR pra que o app
    funcione mesmo se houver problema com fetch JS no celular.

    Args:
        request: Request atual.
        username: Username autenticado, se houver.

    Returns:
        Resposta HTML do controle mobile ou redirect.
    """
    if not username:
        return RedirectResponse(url="/login?next=/mobile")

    # Mobile nao usa mais ``service_types`` (a aba Live foi removida do
    # celular). Mantemos network pra exibir info de rede e qr code se
    # precisar no futuro.
    return templates.TemplateResponse(
        request=request,
        name="mobile.html",
        context={
            "username": username,
            "network": _network_info(),
        },
    )


# ---------------------------------------------------------------- tela de palco


def _palco_liberado(k: str | None, username: str | None) -> bool:
    """O palco abre com login ou com a chave do link (para a TV de retorno)."""
    if username:
        return True
    from app.repositories.app_settings_repository import AppSettingsRepository  # noqa: PLC0415

    chave = AppSettingsRepository().get("palco_chave") or ""
    return bool(k and chave and secrets.compare_digest(k, chave))


@router.get("/palco", response_class=HTMLResponse)
def palco(
    request: Request,
    k: str | None = None,
    username: str | None = Depends(get_current_user_optional),
) -> HTMLResponse:
    """Tela de palco: letra atual, proxima e relogio, em letras grandes."""
    if not _palco_liberado(k, username):
        return RedirectResponse(url="/login?next=/palco")
    return templates.TemplateResponse(request=request, name="palco.html", context={"k": k or ""})


@router.get("/palco/estado")
async def palco_estado(
    k: str | None = None,
    username: str | None = Depends(get_current_user_optional),
) -> JSONResponse:
    """O que a tela de palco mostra. Fica fora de /api porque aceita a chave do link."""
    if not _palco_liberado(k, username):
        return JSONResponse({"detail": "Sem acesso."}, status_code=401)
    from app.services.holyrics_service import HolyricsService  # noqa: PLC0415

    estado: dict = {"ok": False, "titulo": "", "tipo": None, "atual": "", "proximo": "",
                    "slide": 0, "total": 0, "contagem": None}
    try:
        servico = HolyricsService()
        ap = await servico.current_presentation(include_slides=True)
        estado["ok"] = True
        if ap and ap.get("slide_type") not in ("blank", "black", "wallpaper"):
            slides = ap.get("slides") or []
            n = int(ap.get("slide_number") or 0)
            textos = {int(s.get("number") or i + 1): s.get("text") or "" for i, s in enumerate(slides)}
            estado.update(
                titulo=ap.get("name") or "",
                tipo=ap.get("type"),
                slide=n,
                total=int(ap.get("total_slides") or len(slides)),
                atual=textos.get(n, ""),
                proximo=textos.get(n + 1, ""),
            )
        try:
            cp = await servico.get_cp_info()
            if cp.get("countdown_show"):
                estado["contagem"] = int(cp.get("countdown_time") or 0)
        except Exception:  # noqa: BLE001 - token sem permissao de GetCPInfo
            pass
    except Exception as exc:  # noqa: BLE001
        estado["erro"] = str(exc)
    return JSONResponse(estado)
