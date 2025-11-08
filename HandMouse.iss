; HandMouse Inno Setup installer script
; Save as HandMouse.iss and compile with Inno Setup (ISCC.exe)

#define MyAppName "HandMouse"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Seu Nome ou Empresa"
#define MyAppURL "https://github.com/SEU_USUARIO/HandMouse"
#define MyAppExeName "HandMouse.exe"

[Setup]
AppId={{2DE3F5C8-3D2D-4C9A-B4A5-5A4E5F0C1A77}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableDirPage=no
DisableProgramGroupPage=no
LicenseFile=
OutputDir=.
OutputBaseFilename=HandMouse-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupIconFile=pinch_right_minimal.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
PrivilegesRequired=admin
ChangesAssociations=no

[Languages]
Name: "portuguese"; MessagesFile: "compiler:Languages\Portuguese.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "autostart"; Description: "Iniciar o {#MyAppName} com o Windows"; GroupDescription: "Opções"; Flags: unchecked

[Files]
; Coloque estes arquivos na mesma pasta deste .iss antes de compilar:
; - dist\HandMouse.exe (gerado pelo PyInstaller)
; - pinch_right_minimal.ico (ícone do app)
Source: "dist\HandMouse.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "pinch_right_minimal.ico"; DestDir: "{app}"; Flags: ignoreversion
; (Opcional) README
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion nocompression; Tasks: 

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\pinch_right_minimal.ico"
Name: "{commondesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\pinch_right_minimal.ico"

[Run]
; Executar após instalar (mostrar checkbox)
Filename: "{app}\{#MyAppExeName}"; Description: "Executar {#MyAppName} agora"; Flags: nowait postinstall skipifsilent

[Registry]
; Autostart (opcional)
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "{#MyAppName}"; ValueData: """{app}\{#MyAppExeName}"""; Tasks: autostart

[Code]
// (Opcional) Poderia incluir validações aqui
