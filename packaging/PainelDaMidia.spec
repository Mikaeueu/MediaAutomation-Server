# PyInstaller spec - empacota o launcher como exe unico do Windows.
import os
from pathlib import Path
from PyInstaller.utils.hooks import collect_submodules

block_cipher = None
project_root = Path(SPECPATH).parent

extra_hidden = []
for pkg in ("pydantic", "pydantic_core", "pydantic_settings",
            "fastapi", "starlette", "uvicorn",
            "httpx", "httpcore", "websockets",
            "jwt", "anyio", "sniffio"):
    try:
        extra_hidden += collect_submodules(pkg)
    except Exception:
        pass

a = Analysis(
    [str(project_root / "launcher" / "main.py")],
    pathex=[str(project_root)],
    binaries=[],
    datas=[
        (str(project_root / "app" / "templates"), "app/templates"),
        (str(project_root / "app" / "static"), "app/static"),
        (str(project_root / "app" / "data"), "app/data"),
        (str(project_root / ".env.example"), "."),
        *[(str(f), "launcher") for f in (project_root / "launcher").glob("icone*.png")],
    ],
    hiddenimports=[
        "uvicorn.logging",
        "uvicorn.loops.auto",
        "uvicorn.protocols.http.auto",
        "uvicorn.protocols.http.h11_impl",
        "uvicorn.protocols.http.httptools_impl",
        "uvicorn.protocols.websockets.auto",
        "uvicorn.lifespan.on",
        "app", "app.main", "app.config", "app.database",
        "app.core.security", "app.core.dependencies", "app.core.holyrics_store",
        "app.routers.auth", "app.routers.holyrics",
        "app.routers.holyrics_songs",
        "app.routers.live_generator", "app.routers.network",
        "app.routers.obs", "app.routers.pages",
        "app.routers.service_types", "app.routers.shutdown",
        "app.services.auth_service", "app.services.holyrics_service",
        "app.services.holyrics_songs_service",
        "app.services.network_service", "app.services.obs_service",
        "app.services.scheduler_service", "app.services.shutdown_service",
        "app.services.system_service",
        "app.services.title_generator_service",
        "app.repositories.app_settings_repository",
        "simpleobsws",
        "segno",
        "bcrypt",
        "requests",
        "urllib3",
        "certifi",
        "charset_normalizer",
        "idna",
        "launcher.updater",
        "dotenv",
        "multipart", "python_multipart",
        "sqlite3",
        *extra_hidden,
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Dados que o Windows mostra (Gerenciador de Tarefas, Propriedades do arquivo).
import re as _re
from PyInstaller.utils.win32.versioninfo import (
    FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct,
    VSVersionInfo,
)
_versao = _re.search(r'__version__ = "([^"]+)"',
                     (project_root / "launcher" / "version.py").read_text(encoding="utf-8")).group(1)
_numeros = tuple(int(n) for n in (_versao.split(".") + ["0", "0", "0"])[:4])
versao_windows = VSVersionInfo(
    ffi=FixedFileInfo(filevers=_numeros, prodvers=_numeros),
    kids=[
        StringFileInfo([StringTable("041604B0", [
            StringStruct("CompanyName", "IgrejaKit"),
            StringStruct("FileDescription", "Painel da Mídia"),
            StringStruct("FileVersion", _versao),
            StringStruct("InternalName", "PainelDaMidia"),
            StringStruct("OriginalFilename", "PainelDaMidia.exe"),
            StringStruct("ProductName", "Painel da Mídia"),
            StringStruct("ProductVersion", _versao),
            StringStruct("LegalCopyright", "IgrejaKit"),
        ])]),
        VarFileInfo([VarStruct("Translation", [0x0416, 1200])]),
    ],
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name="PainelDaMidia",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(project_root / "packaging" / "icone.ico"),
    version=versao_windows,
)
