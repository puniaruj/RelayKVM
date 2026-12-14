; Copyright (C) 2026 Aruj Punia
; SPDX-License-Identifier: GPL-3.0-only
#ifndef RelayVersion
  #error Pass RelayVersion from src/updates.py
#endif
[Setup]
AppId=io.github.puniaruj.relaykvm
AppName=Relay KVM
AppVersion={#RelayVersion}
AppPublisher=puniaruj
AppPublisherURL=https://github.com/puniaruj/RelayKVM
AppSupportURL=https://github.com/puniaruj/RelayKVM/issues
DefaultDirName={localappdata}\Programs\RelayKVM
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
DisableDirPage=auto
OutputDir=..
OutputBaseFilename=Relay-Windows-Setup
SetupIconFile=..\relay.ico
UninstallDisplayIcon={app}\Relay.exe
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
SetupLogging=yes
#ifdef Production
SignTool=relay
SignedUninstaller=yes
#endif

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\Relay\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Relay KVM"; Filename: "{app}\Relay.exe"
Name: "{autodesktop}\Relay KVM"; Filename: "{app}\Relay.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Relay.exe"; Description: "Launch Relay"; Flags: nowait postinstall skipifsilent

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  Current: String;
  RunPath: String;
begin
  if CurUninstallStep = usUninstall then begin
    RunPath := 'Software\Microsoft\Windows\CurrentVersion\Run';
    if RegQueryStringValue(HKCU, RunPath, 'RelayKVM', Current) then
      if Pos(Lowercase(ExpandConstant('{app}\Relay.exe')), Lowercase(Current)) > 0 then
        RegDeleteValue(HKCU, RunPath, 'RelayKVM');
  end;
end;
