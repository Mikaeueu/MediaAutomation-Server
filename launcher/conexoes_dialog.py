"""Janela "OBS e Holyrics" do launcher: senha do OBS e token do Holyrics.

Grava no mesmo banco que o servidor usa, sem passar pelo navegador. O servidor
pega a mudanca sozinho: o Holyrics le a config a cada chamada e o OBS reconecta
quando percebe que a config salva mudou (``OBSService.ensure_connected``).
"""

from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import threading
from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


def config_do_obs_local() -> dict | None:
    """Le porta e senha do OBS WebSocket instalado neste PC (OBS 28 ou mais novo).

    Returns:
        ``{"port", "password", "ativo"}`` ou ``None`` se o OBS nao tem o arquivo.
    """
    appdata = os.environ.get("APPDATA")
    if not appdata:
        return None
    arquivo = Path(appdata) / "obs-studio" / "plugin_config" / "obs-websocket" / "config.json"
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(dados, dict):
        return None
    # Sem autenticacao no OBS a senha guardada nao vale: o certo e mandar vazio.
    senha = str(dados.get("server_password") or "") if dados.get("auth_required") else ""
    return {
        "port": int(dados.get("server_port") or 4455),
        "password": senha,
        "ativo": bool(dados.get("server_enabled", True)),
    }


class ConexoesDialog(QDialog):
    """Edita host, porta e senha do OBS e host, porta e token do Holyrics."""

    # (label de status, texto, deu certo) vindo da thread do teste
    _resultado = Signal(object, str, bool)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        from app.core.holyrics_store import load_config  # noqa: PLC0415
        from app.database import init_database  # noqa: PLC0415
        from app.repositories.obs_config_repository import ObsConfigRepository  # noqa: PLC0415

        init_database()
        self._obs_repo = ObsConfigRepository()
        obs = self._obs_repo.get()
        holy = load_config()

        self.setWindowTitle("OBS e Holyrics")
        self.setMinimumWidth(440)
        self._resultado.connect(self._mostrar_resultado)
        layout = QVBoxLayout(self)

        # ---- OBS ----
        caixa_obs = QGroupBox("OBS (WebSocket)")
        form = QFormLayout(caixa_obs)
        self.obs_host = QLineEdit(obs.host)
        self.obs_porta = self._campo_porta(obs.port)
        self.obs_senha = self._campo_segredo(obs.password, "Vazio se o OBS não pede senha")
        form.addRow("Endereço:", self.obs_host)
        form.addRow("Porta:", self.obs_porta)
        form.addRow("Senha:", self.obs_senha)
        self.obs_status = self._rotulo_status()
        botoes = QHBoxLayout()
        ler = QPushButton("Ler do OBS deste PC")
        ler.setToolTip("Copia porta e senha das configurações do WebSocket do OBS instalado aqui")
        ler.clicked.connect(self._ler_obs_local)
        testar = QPushButton("Testar")
        testar.clicked.connect(self._testar_obs)
        botoes.addWidget(ler)
        botoes.addWidget(testar)
        form.addRow(botoes)
        form.addRow(self.obs_status)
        layout.addWidget(caixa_obs)

        # ---- Holyrics ----
        caixa_holy = QGroupBox("Holyrics (API Server)")
        form = QFormLayout(caixa_holy)
        self.holy_host = QLineEdit(holy["host"])
        self.holy_porta = self._campo_porta(holy["port"])
        self.holy_token = self._campo_segredo(
            holy["token"], "Holyrics > Configurações > API Server"
        )
        form.addRow("Endereço:", self.holy_host)
        form.addRow("Porta:", self.holy_porta)
        form.addRow("Token:", self.holy_token)
        self.holy_status = self._rotulo_status()
        testar = QPushButton("Testar")
        testar.clicked.connect(self._testar_holyrics)
        form.addRow(testar)
        form.addRow(self.holy_status)
        layout.addWidget(caixa_holy)

        mostrar = QCheckBox("Mostrar senha e token")
        mostrar.toggled.connect(self._mostrar_segredos)
        layout.addWidget(mostrar)

        dica = QLabel("O servidor usa os dados novos sozinho, sem reiniciar.")
        dica.setWordWrap(True)
        dica.setStyleSheet("color: #94a3b8;")
        layout.addWidget(dica)

        caixa = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        caixa.button(QDialogButtonBox.Save).setText("Salvar")
        caixa.button(QDialogButtonBox.Cancel).setText("Cancelar")
        caixa.accepted.connect(self._salvar)
        caixa.rejected.connect(self.reject)
        layout.addWidget(caixa)

    # ---------------------- Campos ----------------------

    @staticmethod
    def _campo_porta(valor: int) -> QSpinBox:
        campo = QSpinBox()
        campo.setRange(1, 65535)
        campo.setValue(int(valor))
        return campo

    @staticmethod
    def _campo_segredo(valor: str, dica: str) -> QLineEdit:
        campo = QLineEdit(valor or "")
        campo.setEchoMode(QLineEdit.Password)
        campo.setPlaceholderText(dica)
        return campo

    @staticmethod
    def _rotulo_status() -> QLabel:
        rotulo = QLabel("")
        rotulo.setWordWrap(True)
        return rotulo

    def _mostrar_segredos(self, mostrar: bool) -> None:
        modo = QLineEdit.Normal if mostrar else QLineEdit.Password
        self.obs_senha.setEchoMode(modo)
        self.holy_token.setEchoMode(modo)

    def _mostrar_resultado(self, rotulo: QLabel, texto: str, ok: bool) -> None:
        rotulo.setStyleSheet(f"color: {'#4ade80' if ok else '#f87171'};")
        rotulo.setText(texto)

    # ---------------------- Acoes ----------------------

    def _ler_obs_local(self) -> None:
        dados = config_do_obs_local()
        if dados is None:
            self._mostrar_resultado(
                self.obs_status,
                "Não achei as configurações do OBS neste PC (precisa do OBS 28 ou mais novo).",
                False,
            )
            return
        self.obs_host.setText("localhost")
        self.obs_porta.setValue(dados["port"])
        self.obs_senha.setText(dados["password"])
        if dados["ativo"]:
            texto, ok = "Dados copiados do OBS. Clique em Salvar.", True
        else:
            texto, ok = (
                "Dados copiados, mas o servidor WebSocket está desligado no OBS "
                "(Ferramentas > Configurações do servidor WebSocket).",
                False,
            )
        self._mostrar_resultado(self.obs_status, texto, ok)

    def _rodar_teste(self, rotulo: QLabel, teste) -> None:
        """Roda ``teste()`` (corrotina) numa thread para nao travar a janela."""
        rotulo.setStyleSheet("")
        rotulo.setText("Testando...")

        def worker() -> None:
            try:
                resposta = asyncio.run(teste())
            except Exception as exc:  # noqa: BLE001
                resposta = {"ok": False, "message": str(exc)}
            ok = bool(resposta.get("ok"))
            if ok and resposta.get("obs_version"):
                texto = f"Conectou (OBS {resposta['obs_version']})."
            elif ok:
                texto = "Conectou."
            else:
                texto = resposta.get("message") or "Não conectou."
            # A janela pode ter sido fechada enquanto testava.
            try:
                self._resultado.emit(rotulo, texto, ok)
            except RuntimeError:
                pass

        threading.Thread(target=worker, name="teste-conexao", daemon=True).start()

    def _testar_obs(self) -> None:
        from app.services.obs_service import OBSService  # noqa: PLC0415

        host, porta, senha = self.obs_host.text().strip(), self.obs_porta.value(), self.obs_senha.text()
        self._rodar_teste(
            self.obs_status, lambda: OBSService().test_connection(host, porta, senha)
        )

    def _testar_holyrics(self) -> None:
        from app.services.holyrics_service import HolyricsService  # noqa: PLC0415

        host = self.holy_host.text().strip()
        if host.lower() == "localhost":
            host = "127.0.0.1"  # mesmo motivo do HolyricsService: falha rapido
        porta, token = self.holy_porta.value(), self.holy_token.text().strip()
        self._rodar_teste(
            self.holy_status, lambda: HolyricsService.test_connection(host, porta, token)
        )

    def _salvar(self) -> None:
        from app.core.holyrics_store import save_config  # noqa: PLC0415
        from app.models.obs_config import ObsConfig  # noqa: PLC0415

        try:
            atual = self._obs_repo.get()
            self._obs_repo.save(
                ObsConfig(
                    host=self.obs_host.text(),
                    port=self.obs_porta.value(),
                    password=self.obs_senha.text().strip(),
                    auto_connect=atual.auto_connect,
                )
            )
            save_config(
                {
                    "host": self.holy_host.text().strip(),
                    "port": self.holy_porta.value(),
                    "token": self.holy_token.text().strip(),
                }
            )
        except (ValueError, sqlite3.Error) as exc:
            QMessageBox.warning(self, "Não salvou", f"Confira os campos: {exc}")
            return
        self.accept()
