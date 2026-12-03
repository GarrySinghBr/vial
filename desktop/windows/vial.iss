; Windows installer for the Vial desktop app (Inno Setup 6).
;
; Build the app with PyInstaller first (desktop/dist/Vial), then from
; desktop/windows:
;
;     iscc /DAppVersion=0.3.0 vial.iss
;
; Installs for the current user only, so no administrator prompt. Your data
; lives in %LOCALAPPDATA%\Vial, outside the install folder, and is kept when
; Vial is uninstalled or upgraded.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
AppId={{6F1C2E4B-7A9D-4E1F-9B3C-2D5A8E7F4C10}
AppName=Vial
AppVersion={#AppVersion}
AppVerName=Vial {#AppVersion}
AppPublisher=The Vial authors
AppPublisherURL=https://github.com/GarrySinghBr/vial
AppSupportURL=https://github.com/GarrySinghBr/vial/issues
DefaultDirName={localappdata}\Programs\Vial
DefaultGroupName=Vial
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Vial-{#AppVersion}-windows-setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\Vial.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
LicenseFile=..\..\LICENSE

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\Vial\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\Vial"; Filename: "{app}\Vial.exe"
Name: "{autodesktop}\Vial"; Filename: "{app}\Vial.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Vial.exe"; Description: "Open Vial"; Flags: nowait postinstall skipifsilent

[Messages]
UninstalledAll=Vial was removed. Your results are still in %LOCALAPPDATA%\Vial; delete that folder if you no longer want them.
