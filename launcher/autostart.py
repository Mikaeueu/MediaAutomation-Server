"""Liga/desliga o launcher como autostart no Windows.

Usa o registro do Windows (HKEY_CURRENT_USER...Run) que e o jeito mais
robusto e nao depende de criar atalhos .lnk (que exigiriam pywin32).
"""

import sys

REGISTRY_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_NAME = "PainelDaMidia"
# Ate a 0.9.2 o programa se chamava MediaAutomationServer, e a entrada do
# registro apontava para MediaAutomationServer.exe, que o instalador novo apaga.
NOMES_ANTIGOS = ("MediaAutomationServer",)
# Quem abre pelo autostart quer o servidor no ar sem clicar em nada (o celular
# da equipe de midia precisa dele assim que o PC liga).
ARG_INICIAR = "--iniciar-servidor"


def is_enabled() -> bool:
    """Retorna ``True`` se o autostart esta ativo no registro."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import winreg  # type: ignore
    except ImportError:
        return False
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
            try:
                winreg.QueryValueEx(key, APP_NAME)
                return True
            except FileNotFoundError:
                return False
    except OSError:
        return False


def enable(executable_path: str) -> bool:
    """Adiciona o launcher ao autostart do usuario.

    Args:
        executable_path: Caminho absoluto do exe ou script a executar.

    Returns:
        ``True`` em sucesso.
    """
    if not sys.platform.startswith("win"):
        return False
    try:
        import winreg  # type: ignore
    except ImportError:
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            quoted = f'"{executable_path}" {ARG_INICIAR}'
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, quoted)
        return True
    except OSError:
        return False


def comando_atual() -> str | None:
    """Linha de comando registrada no autostart, ou ``None``."""
    if not sys.platform.startswith("win"):
        return None
    try:
        import winreg  # type: ignore
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, REGISTRY_KEY) as key:
            return str(winreg.QueryValueEx(key, APP_NAME)[0])
    except (ImportError, OSError):
        return None


def disable() -> bool:
    """Remove o launcher do autostart."""
    if not sys.platform.startswith("win"):
        return False
    try:
        import winreg  # type: ignore
    except ImportError:
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        return True
    except OSError:
        return False


def migrar_nome_antigo(executable_path: str) -> bool:
    """Troca a entrada do nome antigo pela nova, apontando para o exe atual.

    Returns:
        ``True`` se havia entrada antiga (e o autostart continua ligado).
    """
    if not sys.platform.startswith("win"):
        return False
    try:
        import winreg  # type: ignore
    except ImportError:
        return False
    achou = False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, REGISTRY_KEY, 0,
            winreg.KEY_QUERY_VALUE | winreg.KEY_SET_VALUE,
        ) as key:
            for nome in NOMES_ANTIGOS:
                try:
                    winreg.QueryValueEx(key, nome)
                except FileNotFoundError:
                    continue
                winreg.DeleteValue(key, nome)
                achou = True
    except OSError:
        return False
    if achou:
        enable(executable_path)
    return achou
