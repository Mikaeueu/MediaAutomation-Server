# Painel da Mídia (IgrejaKit), antigo MediaAutomationServer

Programa da equipe de mídia da igreja: um launcher desktop (PySide6) que roda um servidor
FastAPI no mesmo processo. Pelo celular (`http://IP_DO_PC:8000/mobile`) a equipe controla o
OBS (cenas, live), o Holyrics (letras e Bíblia), gera título/descrição da live e agenda o
desligamento do PC.

## Rodar e testar
- `launcher.bat`: abre o launcher em modo dev. `start.bat`: só o servidor, com reload.
- Testes: `.venv\Scripts\python -m pytest -q -p no:anyio` (banco e chave em pasta temporária;
  nunca usam `data/app.db`).
- CSS: o painel usa Tailwind compilado (`app/static/css/app.css`, versionado) e Alpine em
  `app/static/vendor/`, sem CDN, para abrir sem internet. Mudou classes num template ou JS?
  Rode `build_css.bat` (precisa do Node.js) e versione o `app.css` gerado.
- Logo (selo do telão, par do selo da Arca do IgrejaKit): a fonte é `packaging/marca/gerar_marca.py`.
  Mudou o desenho? Rode `python packaging/marca/gerar_marca.py` (Pillow + Chrome ou Edge): ele
  refaz os SVGs, os ícones do painel (`app/static/icons`), do launcher (`launcher/icone*.png`) e o
  `packaging/icone.ico` do exe e do instalador.

## Regras
- Nunca ler nem mostrar o `.env`, o `data/secret.key` nem o banco de quem usa.
- A chave que assina o login NUNCA pode ser a padrão: se `SECRET_KEY` estiver vazia ou
  `change-me`, o programa gera uma aleatória em `secret.key`, ao lado do banco
  (`%LOCALAPPDATA%\MediaAutomationServer\data` no exe). Até a 0.7.20 o exe assinava com `change-me`.
- Nome: até a 0.9.2 era MediaAutomationServer; desde a 0.9.3 é "Painel da Mídia" (exe
  `PainelDaMidia.exe`). Continuam com o nome antigo, de propósito: a pasta de dados em
  `%LOCALAPPDATA%` (perderia o banco de quem atualiza), o repositório do GitHub (as versões
  instaladas procuram atualização lá) e o `AppId` do instalador (faz instalar por cima).
- Toda rota de `/api/*` exige login (`dependencies=[Depends(get_current_user)]` no router).
  A única rota de dados fora de `/api` é `/palco/estado` (tela de palco da TV): aceita login ou
  a chave do link (`palco_chave` em `app_settings`) e só lê o que está no telão.
- Atualização: o launcher olha a release mais recente do GitHub
  (`Mikaeueu/MediaAutomation-Server`). O Supabase de antes (até a 0.7.20) foi apagado, então quem
  está na 0.7.20 ou antes precisa instalar a 0.8.0 à mão uma vez.
- Branch principal: `main` (desde a 0.8.0, PR #5). As branches `oi` e `loucura` são antigas.

## Publicar uma versão
1. Subir a versão em `launcher/version.py` e em `packaging/installer.iss` (`AppVersion`).
2. Rodar os testes e depois `packaging\build_installer.bat` (PyInstaller + Inno Setup 6).
   Gera `packaging\output\PainelDaMidia-Setup-X.Y.Z.exe`.
3. Testar o exe: `dist\PainelDaMidia.exe --iniciar-servidor` precisa responder em
   `http://127.0.0.1:8000/login`.
4. `gh release create vX.Y.Z packaging/output/PainelDaMidia-Setup-X.Y.Z.exe` com as notas.
   Escreva `[obrigatoria]` nas notas para marcar como obrigatória.
