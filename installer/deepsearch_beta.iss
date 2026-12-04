; Inno Setup Script for Deep Search Beta (v0.2.0-beta)
; Compile with Inno Setup 6 (ISCC.exe) after running PyInstaller on DeepSearch/main.py

[Setup]
AppId={{7D5E8B6C-9F3A-4C1E-9A2E-1234567890AB}
AppName=Deep Search (Beta)
AppVersion=0.2.0-beta
AppPublisher=NexaTech
DefaultDirName={localappdata}\DeepSearchBeta
DefaultGroupName=Deep Search Beta
OutputDir=..\dist
OutputBaseFilename=DeepSearch-0.2.0-beta-Setup
Compression=lzma2
SolidCompression=yes
PrivilegesRequired=lowest
UninstallDisplayIcon={app}\DeepSearch.exe

[Files]
Source: "..\dist\DeepSearch\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Deep Search Beta"; Filename: "{app}\DeepSearch.exe"
Name: "{group}\Uninstall Deep Search Beta"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Deep Search Beta"; Filename: "{app}\DeepSearch.exe"

[Run]
Filename: "{app}\DeepSearch.exe"; Description: "Launch Deep Search (Beta)"; Flags: nowait postinstall skipifsilent
