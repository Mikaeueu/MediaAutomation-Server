; Inno Setup script - cria o instalador do Painel da Mídia (IgrejaKit).
;
; Como usar:
;   1. Instale o Inno Setup 6: https://jrsoftware.org/isdl.php
;   2. Gere o exe com PyInstaller primeiro (ver PainelDaMidia.spec).
;   3. Abra este arquivo no Inno Setup Compiler e clique em "Compile".
;
; Saida: packaging/output/PainelDaMidia-Setup-X.Y.Z.exe
; Arquivo em UTF-8 com BOM (o Inno so le acento assim).

#define AppName "Painel da Mídia"
#define AppVersion "0.9.3"
#define AppPublisher "IgrejaKit"
#define AppURL "https://igrejakit.com.br"
#define AppExeName "PainelDaMidia.exe"
; Nome ate a 0.9.2: o exe e os atalhos antigos sao apagados ao atualizar.
#define NomeAntigo "MediaAutomationServer"

[Setup]
; AppId NUNCA muda: e o que faz a versao nova instalar por cima da antiga.
AppId={{A2F8C3D4-1234-5678-9ABC-DEF012345678}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher={#AppPublisher}
AppPublisherURL={#AppURL}
AppSupportURL={#AppURL}
AppVerName={#AppName} {#AppVersion}
; Instalacao nova vai para PainelDaMidia; quem atualiza continua na pasta de antes.
DefaultDirName={autopf}\PainelDaMidia
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
OutputDir=output
OutputBaseFilename=PainelDaMidia-Setup-{#AppVersion}
Compression=lzma2/ultra
SolidCompression=yes
WizardStyle=modern
; Requer admin (UAC) pra instalar em C:\Program Files [(x86)].
; {autopf} resolve automaticamente: 64-bit -> "Program Files",
; 32-bit -> "Program Files (x86)".
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64compatible
; MinVersion: omitido. Inno Setup 6 ja requer Win 7+ por padrao;
; verificacao de "Win 10 ou superior" pode ser adicionada via [Code]
; se necessario no futuro.
UninstallDisplayIcon={app}\{#AppExeName}
SetupIconFile=icone.ico

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na area de trabalho"; GroupDescription: "Atalhos:"
Name: "startupshortcut"; Description: "Iniciar com o Windows"; GroupDescription: "Atalhos:"; Flags: unchecked

[InstallDelete]
Type: files; Name: "{app}\{#NomeAntigo}.exe"
Type: files; Name: "{group}\{#NomeAntigo}.lnk"
Type: files; Name: "{autodesktop}\{#NomeAntigo}.lnk"
Type: files; Name: "{userdesktop}\{#NomeAntigo}.lnk"
Type: files; Name: "{userstartup}\{#NomeAntigo}.lnk"

[Files]
Source: "..\dist\{#AppExeName}"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#AppName}"; Filename: "{app}\{#AppExeName}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: desktopicon
Name: "{userstartup}\{#AppName}"; Filename: "{app}\{#AppExeName}"; Tasks: startupshortcut

[Run]
Filename: "{app}\{#AppExeName}"; Description: "Abrir {#AppName}"; Flags: nowait postinstall skipifsilent
