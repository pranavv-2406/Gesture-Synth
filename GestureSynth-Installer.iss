; Gesture Synth Windows Installer
; Copyright (c) 2026 Pranav S. Viswanadham.
; All rights reserved.

#define MyAppName "Gesture Synth"
#define MyAppVersion "1.1.0"
#define MyAppPublisher "Pranav S. Viswanadham"
#define MyAppExeName "GestureSynth.exe"
#define DoubleAmp(Value) StringChange(Value, "&", "&&")
#define EscapeConstArgument(Value) StringChange(StringChange(StringChange(Value, "%", "%25"), ",", "%2c"), "}", "%7d")

[Setup]
; Application identification
AppId={{DEB9EF03-B4F7-4CFF-BF41-137AE040D39C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}

; Application icons
SetupIconFile=C:\Users\surya\OneDrive\Documents\Gesture synth\GestureSynth.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

; Installation directory
DefaultDirName={autopf}\{#MyAppName}

; Architecture requirements
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

; Installer appearance and behavior
DisableProgramGroupPage=yes
OutputDir=C:\Users\surya\OneDrive\Documents\Gesture synth\dist
OutputBaseFilename=GestureSynth-Setup-1.1.0
SolidCompression=yes
WizardStyle=modern dark windows11

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "C:\Users\surya\OneDrive\Documents\Gesture synth\dist\GestureSynth\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#DoubleAmp(MyAppName)}}"; Flags: nowait postinstall skipifsilent