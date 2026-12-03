; Windows installer for the Vial desktop app (Inno Setup 6).
;
; Build the app with PyInstaller first (desktop/dist/Vial), then from
; desktop/windows:
;
;     iscc /DAppVersion=0.3.0 vial.iss
;
; A streamlined installer: double-click, a few seconds of progress, then a
; "Vial is installed" page that opens Vial. No welcome, licence, folder or
; confirmation pages. It installs for the current user only, so there's no
; administrator prompt. Your data lives in %LOCALAPPDATA%\Vial, outside the
; install folder, and is kept when Vial is upgraded or uninstalled.
;
; Artwork comes from ..\assets\make_installer_art.py.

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
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Vial-{#AppVersion}-windows-setup
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\Vial.exe
UninstallDisplayName=Vial
Compression=lzma2/max
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

; Straight to installing.
DisableWelcomePage=yes
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
DisableFinishedPage=no
AlwaysShowComponentsList=no

; Look.
WizardStyle=modern
WizardImageFile=..\assets\wizard-100.bmp,..\assets\wizard-150.bmp,..\assets\wizard-200.bmp
WizardSmallImageFile=..\assets\wizard-small-100.bmp,..\assets\wizard-small-150.bmp,..\assets\wizard-small-200.bmp
WizardImageStretch=yes

[Files]
Source: "..\dist\Vial\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion
Source: "..\..\LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"

[Icons]
Name: "{autoprograms}\Vial"; Filename: "{app}\Vial.exe"

[Run]
Filename: "{app}\Vial.exe"; Description: "Open Vial now"; Flags: nowait postinstall skipifsilent

[Messages]
SetupWindowTitle=Vial Setup
WizardInstalling=Installing Vial
InstallingLabel=This takes a few seconds.
FinishedHeadingLabel=Vial is installed
FinishedLabelNoIcons=Find it in the Start menu any time. Your results are kept in your own user folder, and stay there if you ever uninstall.
FinishedLabel=Find it in the Start menu any time. Your results are kept in your own user folder, and stay there if you ever uninstall.
ClickFinish=
ButtonFinish=&Finish
UninstalledAll=Vial was removed. Your results are still in %LOCALAPPDATA%\Vial; delete that folder if you no longer want them.
