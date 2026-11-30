; Inno Setup 6 script for PCB RF & Signal Integrity Studio
; Produces a compact, no-admin-required Windows Installer: dist\PCB_RF_Studio_Setup.exe

#define MyAppName "PCB RF & Signal Integrity Studio"
#define MyAppShort "PCB RF Studio"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "BillBanakos"
#define MyAppURL "https://github.com/BillBanakos/PCB_Design_Studio"
#define MyAppExeName "PCB_RF_Studio.exe"

[Setup]
AppId={{8E92D4A1-6C7F-4D2B-9A3E-5B7C1F4A8920}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={localappdata}\Programs\{#MyAppShort}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=dist
OutputBaseFilename=PCB_RF_Studio_Setup
LicenseFile=LICENSE
SetupIconFile=pcb_studio\assets\app_icon.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\PCB_RF_Studio\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppShort}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
