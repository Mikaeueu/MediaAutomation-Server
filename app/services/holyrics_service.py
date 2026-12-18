import asyncio

import httpx

from app.core.holyrics_store import load_config


# Um cliente HTTP reaproveitado (mantem a conexao aberta entre comandos, o que
# deixa "proximo slide" mais rapido). Fica preso ao loop de eventos em que foi
# criado; se o loop mudar (testes), cria outro.
_cliente_http: httpx.AsyncClient | None = None
_cliente_loop: asyncio.AbstractEventLoop | None = None


def _cliente() -> httpx.AsyncClient:
    global _cliente_http, _cliente_loop
    loop = asyncio.get_running_loop()
    if _cliente_http is None or _cliente_loop is not loop or _cliente_http.is_closed:
        _cliente_http = httpx.AsyncClient(timeout=5)
        _cliente_loop = loop
    return _cliente_http


class HolyricsError(Exception):
    """Erro genérico da API do Holyrics."""
    pass


class HolyricsConnectionError(Exception):
    """Erro de conexão com o Holyrics."""
    pass


class HolyricsService:
    """
    Cliente para comunicação com a API local do Holyrics.

    A API do Holyrics usa o padrão:
        POST http://HOST:PORT/api/METHOD?token=TOKEN
    com body JSON e resposta no formato:
        {"status": "ok", "data": ...}  ou  {"status": "error", "message": "..."}
    """

    # ============================================================
    # 🔹 INIT
    # ============================================================

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        token: str | None = None,
    ):
        if host and port:
            self.host = host
            self.port = port
            self.token = token or ""
        else:
            config = load_config()
            if not config["token"]:
                raise HolyricsConnectionError("Holyrics não configurado")
            self.host = config["host"]
            self.port = config["port"]
            self.token = config.get("token", "")

        # "localhost" no Windows tenta IPv6 primeiro e, com o Holyrics fechado,
        # cada chamada demora ~2 s para falhar. O Holyrics escuta em IPv4.
        endereco = "127.0.0.1" if self.host.strip().lower() == "localhost" else self.host
        self.base_url = f"http://{endereco}:{self.port}"

    # ============================================================
    # 🔹 TESTE DE CONEXÃO (sem depender do init)
    # ============================================================

    @staticmethod
    async def test_connection(host: str, port: int, token: str) -> dict:
        """
        Testa conexão diretamente sem usar a config salva.
        Chama GetCPInfo que é o endpoint mais leve de "ping".
        """
        url = f"http://{host}:{port}/api/GetCPInfo?token={token}"

        try:
            async with httpx.AsyncClient(timeout=5) as client:
                res = await client.post(url, json={})
        except httpx.ConnectError:
            return {
                "ok": False,
                "message": f"Não foi possível conectar em {host}:{port}. "
                           "Verifique se o Holyrics está aberto e a API Server está ativada "
                           "(Holyrics > Configurações > API Server).",
            }
        except httpx.TimeoutException:
            return {
                "ok": False,
                "message": f"Timeout ao conectar em {host}:{port}. "
                           "Verifique host/porta e se o firewall permite a conexão.",
            }
        except Exception as e:
            return {"ok": False, "message": f"Erro inesperado: {e}"}

        if res.status_code == 401:
            return {"ok": False, "message": "Token inválido (HTTP 401)."}

        if res.status_code != 200:
            return {"ok": False, "message": f"HTTP {res.status_code}"}

        try:
            data = res.json()
        except Exception:
            return {"ok": False, "message": "Resposta inválida (não é JSON)."}

        if data.get("status") == "error":
            return {
                "ok": False,
                "message": data.get("message") or "Erro reportado pelo Holyrics",
            }

        return {"ok": True, "message": "Conectado com sucesso"}

    # ============================================================
    # 🔹 CORE REQUEST
    # ============================================================

    async def _post(self, method: str, body: dict | None = None) -> dict:
        """
        Faz POST na API do Holyrics.
        URL: http://HOST:PORT/api/METHOD?token=TOKEN
        """
        url = f"{self.base_url}/api/{method}?token={self.token}"

        try:
            res = await _cliente().post(url, json=body or {})
        except httpx.ConnectError as e:
            raise HolyricsConnectionError(
                f"Não foi possível conectar em {self.host}:{self.port}. "
                "Verifique se o Holyrics está rodando e a API Server está ativa."
            ) from e
        except httpx.TimeoutException as e:
            raise HolyricsConnectionError(
                f"Timeout ao conectar em {self.host}:{self.port}."
            ) from e
        except Exception as e:
            raise HolyricsConnectionError(f"Erro de conexão: {e}") from e

        if res.status_code == 401:
            body_lower = (res.text or "").lower()
            if "unauthorized action" in body_lower:
                raise HolyricsError(
                    f"Ação não autorizada para o token na API do Holyrics ({method}). "
                    "No Holyrics > API Server > Permissões, habilite esta ação para o token."
                )
            raise HolyricsError("Token inválido (HTTP 401).")

        if res.status_code != 200:
            raise HolyricsError(f"HTTP {res.status_code}: {res.text[:200]}")

        try:
            data = res.json()
        except Exception as e:
            raise HolyricsError(f"Resposta inválida (não é JSON): {res.text[:200]}") from e

        if data.get("status") == "error":
            raise HolyricsError(data.get("message") or data.get("error") or "Erro do Holyrics")

        return data

    # ============================================================
    # 🔹 AÇÕES
    # ============================================================

    async def show_verse(self, reference: str, version: str, verse_id: str | None = None) -> dict:
        """Projeta versículo no Holyrics."""
        version_raw = (version or "").strip()
        version_lower = version_raw.lower()
        if version_lower in {"rc", "arc", "pt_arc"}:
            version_key = "pt_arc"
        else:
            version_key = version_raw

        if verse_id:
            try:
                return await self._post("ShowVerse", {
                    "id": verse_id,
                    "version": version_key,
                })
            except HolyricsError as e:
                if "item not found" not in str(e).lower():
                    raise

        return await self._post("ShowVerse", {
            "references": reference,
            "version": version_key,
        })

    async def close(self) -> dict:
        """Fecha projeção atual."""
        return await self._post("CloseCurrentPresentation")

    async def get_versions(self) -> list:
        """Lista versões da Bíblia disponíveis no Holyrics."""
        data = await self._post("GetBibleVersions")
        # A resposta pode ser {"status":"ok","data":["ARC","NVI",...]}
        # ou {"status":"ok","data":{"versions":[...]}} — ajuste conforme
        # o que o seu Holyrics retorna de fato.
        raw = data.get("data", [])
        versions = []
        if isinstance(raw, list):
            versions = raw
        elif isinstance(raw, dict):
            versions = raw.get("versions", [])
        return versions

    async def action_next(self) -> dict:
        """Avanca pro proximo slide da projecao atual (leve, nao reprojeta)."""
        return await self._post("ActionNext")

    async def action_previous(self) -> dict:
        """Volta pro slide anterior da projecao atual (leve, nao reprojeta)."""
        return await self._post("ActionPrevious")

    async def action_go_to_index(self, index: int) -> dict:
        """Pula direto pra um slide especifico (leve, nao reprojeta).

        O nome do metodo mudou entre versoes do Holyrics. Tentamos as
        variacoes conhecidas em ordem; assim que uma responder OK, usa.
        """
        attempts = [
            ("ActionGoToIndex", {"index": int(index)}),
            ("ActionGoToSlideIndex", {"index": int(index)}),
            ("ActionGoToItemIndex", {"index": int(index)}),
            ("ActionGoToSlide", {"index": int(index)}),
            ("ActionGoToSlide", {"slide": int(index)}),
            ("GoToIndex", {"index": int(index)}),
        ]
        last_err: Exception | None = None
        for method, payload in attempts:
            try:
                return await self._post(method, payload)
            except HolyricsError as e:
                last_err = e
                msg = str(e).lower()
                # Se nao for "metodo nao existe" / "nao autorizado",
                # propaga o erro real (ex.: indice invalido).
                if "not found" not in msg and "unauthorized" not in msg:
                    raise
                continue
        raise HolyricsError(
            f"Nao foi possivel navegar via ActionGoTo. Ultimo erro: {last_err}"
        )

    async def get_chapter_verses(
        self, version: str, book: str, chapter: int
    ) -> list[dict]:
        """Tenta buscar texto de todos os versiculos de um capitulo.

        A API do Holyrics nao expoe um endpoint padronizado pra ler
        Biblia (so projetar). Tentamos varios nomes/payloads conhecidos
        e fazemos fallback graceful: se nada funcionar, retorna lista
        vazia (a UI cai pra modo "so numeros").

        Returns:
            Lista de ``{"verse": int, "text": str}``. ``text`` pode
            estar vazio se a API nao retornou.
        """
        version_raw = (version or "").strip()
        version_lower = version_raw.lower()
        if version_lower in {"rc", "arc", "pt_arc"}:
            version_key = "pt_arc"
        else:
            version_key = version_raw

        attempts = [
            ("GetBibleVerses", {"version": version_key, "book": book, "chapter": chapter}),
            ("GetBibleChapter", {"version": version_key, "book": book, "chapter": chapter}),
            ("GetVerse", {"version": version_key, "book": book, "chapter": chapter}),
        ]
        for method, payload in attempts:
            try:
                resp = await self._post(method, payload)
                raw = resp.get("data") or resp.get("verses") or []
                verses: list[dict] = []
                if isinstance(raw, list):
                    for i, item in enumerate(raw, start=1):
                        if isinstance(item, str):
                            verses.append({"verse": i, "text": item})
                        elif isinstance(item, dict):
                            verses.append({
                                "verse": int(item.get("verse") or item.get("number") or i),
                                "text": item.get("text") or item.get("content") or "",
                            })
                if verses:
                    return verses
            except HolyricsConnectionError:
                return []  # Holyrics fora do ar: nao adianta tentar os outros nomes
            except HolyricsError:
                continue
            except Exception:
                continue
        return []

    async def current_presentation(self, include_slides: bool = False) -> dict | None:
        """O que esta no telao agora (``None`` se nada estiver sendo exibido).

        Campos uteis: ``type`` (song, verse, text, ...), ``name``,
        ``slide_number`` (comeca em 1), ``total_slides``, ``slide_type`` e,
        com ``include_slides``, ``slides`` (lista com ``text``).
        """
        body = {"include_slides": True} if include_slides else {}
        data = await self._post("GetCurrentPresentation", body)
        return data.get("data") or None

    async def show_countdown(self, tempo: str, horario_exato: bool, texto: str = "") -> dict:
        """Mostra uma contagem regressiva no telao.

        Args:
            tempo: ``MM:SS`` (quanto falta) ou ``HH:MM`` (com ``horario_exato``).
            horario_exato: Se ``tempo`` e um horario do relogio.
            texto: Frase acima da contagem (ex.: "O culto comeca em").
        """
        body = {"time": tempo, "exact_time": horario_exato, "zero_fill": True}
        if texto:
            body["text_before"] = texto
        return await self._post("ShowCountdown", body)

    async def set_alert(self, texto: str, mostrar: bool) -> dict:
        """Mostra (ou esconde) a faixa de aviso no telao."""
        return await self._post("SetAlert", {"text": texto, "show": mostrar})

    async def get_cp_info(self) -> dict:
        """Dados do painel de comunicacao (inclui a contagem regressiva)."""
        return (await self._post("GetCPInfo")).get("data") or {}

    async def get_status(self) -> dict:
        """Verifica se o Holyrics está online e retorna info do CP."""
        try:
            data = await self._post("GetCPInfo")
            return {"ok": True, "data": data}
        except Exception as e:
            return {"ok": False, "message": str(e)}
