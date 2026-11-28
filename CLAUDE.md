# MediaAutomationServer (Adm Multimídia)

Programa da equipe de mídia da igreja: um launcher desktop (PySide6) que roda um servidor
FastAPI no mesmo processo. Pelo celular (`http://IP_DO_PC:8000/mobile`) a equipe controla o
OBS (cenas, live), o Holyrics (letras e Bíblia), gera título/descrição da live e agenda o
desligamento do PC.

## Rodar e testar
- `launcher.bat`: abre o launcher em modo dev. `start.bat`: só o servidor, com reload.
- Testes: `.venv\Scripts\python -m pytest -q -p no:anyio` (banco e chave em pasta temporária;
  nunca usam `data/app.db`).

## Regras
- Nunca ler nem mostrar o `.env`, o `data/secret.key` nem o banco de quem usa.
- A chave que assina o login NUNCA pode ser a padrão: se `SECRET_KEY` estiver vazia ou
  `change-me`, o programa gera uma aleatória em `secret.key`, ao lado do banco
  (`%LOCALAPPDATA%\MediaAutomationServer\data` no exe). Até a 0.7.20 o exe assinava com `change-me`.
- Toda rota de `/api/*` exige login (`dependencies=[Depends(get_current_user)]` no router).
- Atualização: o launcher olha a release mais recente do GitHub
  (`Mikaeueu/MediaAutomation-Server`). O Supabase de antes (até a 0.7.20) foi apagado, então quem
  está na 0.7.20 ou antes precisa instalar a 0.8.0 à mão uma vez.
- O trabalho atual fica na branch `oi`/`modernizacao-2026-11`. A `main` do GitHub é uma versão
  antiga com Docker.

## Publicar uma versão
1. Subir a versão em `launcher/version.py` e em `packaging/installer.iss` (`AppVersion`).
2. Rodar os testes e depois `packaging\build_installer.bat` (PyInstaller + Inno Setup 6).
   Gera `packaging\output\MediaAutomationServer-Setup-X.Y.Z.exe`.
3. Testar o exe: `dist\MediaAutomationServer.exe --iniciar-servidor` precisa responder em
   `http://127.0.0.1:8000/login`.
4. `gh release create vX.Y.Z packaging/output/MediaAutomationServer-Setup-X.Y.Z.exe` com as notas.
   Escreva `[obrigatoria]` nas notas para marcar como obrigatória.
