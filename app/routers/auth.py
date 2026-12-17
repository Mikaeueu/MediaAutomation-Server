"""Rotas de autenticacao (login e logout)."""

import threading
import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status

from app.core.security import create_access_token
from app.schemas.auth import LoginRequest, LoginResponse
from app.services.auth_service import AuthService


router = APIRouter(prefix="/api/auth", tags=["auth"])


class LimiteDeTentativas:
    """Bloqueia por um tempo o IP que erra a senha muitas vezes seguidas.

    Fica em memoria: e um servidor so, numa rede local. Reiniciar o programa
    zera a contagem, o que e aceitavel aqui.
    """

    def __init__(self, max_erros: int = 5, janela: float = 300, bloqueio: float = 60) -> None:
        self.max_erros = max_erros
        self.janela = janela
        self.bloqueio = bloqueio
        self._erros: dict[str, list[float]] = {}
        self._bloqueado_ate: dict[str, float] = {}
        self._lock = threading.Lock()

    def segundos_bloqueado(self, ip: str) -> int:
        """Quantos segundos faltam para o IP poder tentar de novo (0 = liberado)."""
        with self._lock:
            restante = self._bloqueado_ate.get(ip, 0) - time.monotonic()
            return max(0, int(restante + 0.999))

    def registrar_erro(self, ip: str) -> None:
        agora = time.monotonic()
        with self._lock:
            recentes = [t for t in self._erros.get(ip, []) if agora - t < self.janela]
            recentes.append(agora)
            if len(recentes) >= self.max_erros:
                self._bloqueado_ate[ip] = agora + self.bloqueio
                recentes = []
            self._erros[ip] = recentes

    def registrar_acerto(self, ip: str) -> None:
        with self._lock:
            self._erros.pop(ip, None)
            self._bloqueado_ate.pop(ip, None)

    def limpar(self) -> None:
        with self._lock:
            self._erros.clear()
            self._bloqueado_ate.clear()


limite_login = LimiteDeTentativas()


def get_auth_service() -> AuthService:
    """FastAPI dependency que provem uma instancia de ``AuthService``.

    Returns:
        Instancia recem-criada de ``AuthService``.
    """
    return AuthService()


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
) -> LoginResponse:
    """Valida credenciais e seta um cookie HTTP-only com o JWT.

    Args:
        payload: Corpo da requisicao com username e senha.
        response: Resposta FastAPI (mutada para escrever o cookie).
        service: Servico de autenticacao injetado.

    Raises:
        HTTPException: 401 quando as credenciais sao invalidas; 429 quando o
            IP errou demais e esta esperando.

    Returns:
        Dados do login bem-sucedido.
    """
    ip = request.client.host if request.client else "?"
    espera = limite_login.segundos_bloqueado(ip)
    if espera:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Muitas tentativas erradas. Tente de novo em {espera} segundos.",
            headers={"Retry-After": str(espera)},
        )
    user = service.authenticate(payload.username, payload.password)
    if not user:
        limite_login.registrar_erro(ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario ou senha invalidos.",
        )
    limite_login.registrar_acerto(ip)
    token = create_access_token(subject=user.username)
    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 12,
    )
    return LoginResponse(username=user.username)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    """Encerra a sessao removendo o cookie.

    Args:
        response: Resposta FastAPI (mutada para apagar o cookie).
    """
    response.delete_cookie("access_token")
