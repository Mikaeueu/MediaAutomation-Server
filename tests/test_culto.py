"""Automacao de cenas, roteiro, palco, contagem, programas e status da live."""

import asyncio

import pytest

from app.services import culto_service
from app.services.culto_service import Monitor, classificar
from app.services.obs_service import OBSService


class ObsFalso:
    """Imita o OBSService: guarda a cena atual e as trocas feitas."""

    def __init__(self, cena="Câmera"):
        self.cena = cena
        self.trocas = []
        self.is_connected = True
        self.stream = {"outputActive": False}

    async def current_scene(self):
        return self.cena

    async def switch_scene(self, nome):
        self.cena = nome
        self.trocas.append(nome)

    async def call(self, req, data=None):
        assert req == "GetStreamStatus"
        return self.stream


def rodar(coro):
    return asyncio.run(coro)


@pytest.fixture()
def automacao_ligada(cliente):
    culto_service.gravar_automacao(
        {"ativo": True, "cena_camera": "Câmera", "cena_biblia": "Bíblia",
         "cena_letras": "Letras", "segundos": 10}
    )
    yield
    culto_service.gravar_automacao({"ativo": False})


VERSO = {"type": "verse", "name": "João 3:16"}
MUSICA = {"type": "song", "name": "Castelo Forte", "slide_type": "default"}


def test_classificar():
    assert classificar(None) is None
    assert classificar(VERSO) == "biblia"
    assert classificar(MUSICA) == "letras"
    assert classificar({**MUSICA, "slide_type": "blank"}) is None
    assert classificar({"type": "image"}) is None


def test_troca_e_volta_para_a_camera(automacao_ligada):
    obs = ObsFalso()
    m = Monitor(obs)
    assert rodar(m.passo_automacao(0, VERSO)) == "Bíblia"
    assert rodar(m.passo_automacao(1, VERSO)) is None  # nao troca de novo
    assert rodar(m.passo_automacao(2, None)) is None  # telao vazio: comeca a contar
    assert rodar(m.passo_automacao(11, None)) is None  # 9 s: ainda nao
    assert rodar(m.passo_automacao(12, None)) == "Câmera"
    assert rodar(m.passo_automacao(30, None)) is None  # so volta uma vez
    assert obs.trocas == ["Bíblia", "Câmera"]


def test_respeita_a_cena_escolhida_a_mao(automacao_ligada):
    obs = ObsFalso()
    m = Monitor(obs)
    rodar(m.passo_automacao(0, MUSICA))
    obs.cena = "Púlpito"  # operador trocou no meio do louvor
    rodar(m.passo_automacao(1, MUSICA))
    rodar(m.passo_automacao(2, None))
    assert rodar(m.passo_automacao(20, None)) is None  # nao tira do Púlpito
    assert obs.trocas == ["Letras"]


def test_desligada_nao_mexe(cliente):
    culto_service.gravar_automacao({"ativo": False})
    obs = ObsFalso()
    assert rodar(Monitor(obs).passo_automacao(0, VERSO)) is None
    assert obs.trocas == []


def test_historico_da_live(cliente):
    from app.repositories.culto_repository import LivesRepository

    obs = ObsFalso()
    m = Monitor(obs)
    obs.stream = {"outputActive": True, "outputDuration": 65000, "outputSkippedFrames": 3,
                  "outputTotalFrames": 3900}
    rodar(m.passo_lives())
    obs.stream = {"outputActive": False}
    rodar(m.passo_lives())
    ultima = LivesRepository().ultimas(1)[0]
    assert ultima["duracao_s"] == 65 and ultima["quadros_perdidos"] == 3 and ultima["fim"]


def test_taxa_de_envio(monkeypatch):
    obs = OBSService()
    obs._ultimo_stream, obs._ultimo_kbps = None, 0
    instantes = iter([100.0, 102.0, 103.0])
    monkeypatch.setattr("app.services.obs_service.time.monotonic", lambda: next(instantes))
    assert obs._resumo_stream({"outputActive": True, "outputBytes": 0})["kbps"] == 0
    r = obs._resumo_stream({"outputActive": True, "outputBytes": 750_000})
    assert r["kbps"] == 3000  # 750 KB em 2 s = 3000 kbit/s
    assert obs._resumo_stream({"outputActive": False})["kbps"] == 0


def test_roteiro(logado):
    logado.delete("/api/culto/roteiro")
    a = logado.post("/api/culto/roteiro", json={"tipo": "musica", "titulo": "Castelo Forte",
                                                "dados": {"id": "12"}}).json()
    b = logado.post("/api/culto/roteiro", json={"tipo": "versiculo", "titulo": "João 3:16",
                                                "dados": {"book": "John", "chapter": 3, "verse": 16}}).json()
    assert logado.post("/api/culto/roteiro", json={"tipo": "x", "titulo": "?"}).status_code == 400
    lista = logado.post(f"/api/culto/roteiro/{b['id']}/mover?direcao=-1").json()
    assert [i["titulo"] for i in lista] == ["João 3:16", "Castelo Forte"]
    lista = logado.delete(f"/api/culto/roteiro/{a['id']}").json()
    assert [i["titulo"] for i in lista] == ["João 3:16"]


def test_palco_com_chave_e_sem(cliente, logado):
    caminho = logado.get("/api/culto/palco").json()["caminho"]
    logado.post("/api/auth/logout")
    assert cliente.get("/palco", follow_redirects=False).status_code in (302, 307)
    assert cliente.get("/palco/estado?k=errada").status_code == 401
    assert cliente.get(caminho).status_code == 200
    k = caminho.split("k=")[1]
    estado = cliente.get(f"/palco/estado?k={k}").json()
    assert "atual" in estado and "proximo" in estado


def test_contagem_valida_a_entrada(logado):
    assert logado.post("/api/holyrics/countdown", json={"minutos": 0}).json()["ok"] is False
    assert logado.post("/api/holyrics/countdown", json={"horario": "25:00"}).json()["ok"] is False


def test_programas_so_aceita_arquivo_que_existe(logado, tmp_path):
    assert logado.put("/api/culto/programas", json=[{"caminho": str(tmp_path / "nao.exe")}]).status_code == 400
    exe = tmp_path / "OBS.exe"
    exe.write_bytes(b"")
    r = logado.put("/api/culto/programas", json=[{"caminho": str(exe)}])
    assert r.json() == [{"nome": "OBS", "caminho": str(exe)}]
    logado.put("/api/culto/programas", json=[])


@pytest.mark.parametrize(
    "rota",
    ["/api/culto/automacao", "/api/culto/roteiro", "/api/culto/lives", "/api/culto/palco",
     "/api/culto/programas", "/api/culto/comecar", "/api/obs/stream/start", "/api/holyrics/aviso"],
)
def test_rotas_novas_exigem_login(cliente, rota):
    cliente.cookies.clear()
    assert cliente.get(rota).status_code in (401, 405)
    assert cliente.post(rota, json={}).status_code in (401, 405)
