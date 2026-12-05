; Inno Setup script -> Zukko-Setup-*.exe
; Built by GitHub Actions: iscc /DAppVersion=0.1.0 /DOutputName=Zukko-Setup-Windows packaging\windows\zukko.iss

#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#ifndef OutputName
  #define OutputName "Zukko-Setup-Windows"
#endif

[Setup]
AppId={{6B1E3C4A-2F0D-4E8B-9A57-3D2C1B0A9F81}
AppName=Zukko
AppVersion={#AppVersion}
AppPublisher=Behruz Rustamov
AppPublisherURL=https://github.com/cyberhero200/zukko
DefaultDirName={autopf}\Zukko
DefaultGroupName=Zukko
DisableProgramGroupPage=yes
; No admin rights needed: installs for the current user.
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=..\..\out
OutputBaseFilename={#OutputName}
SetupIconFile=..\..\zukko\assets\zukko.ico
UninstallDisplayIcon={app}\Zukko.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
WizardStyle=modern
WizardImageFile=wizard.bmp,wizard@2x.bmp
WizardSmallImageFile=wizard-small.bmp,wizard-small@2x.bmp

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Ish stolida yorliq yaratish (desktop shortcut)"; GroupDescription: "Qo'shimcha:"

[Files]
Source: "..\..\dist\Zukko\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{group}\Zukko"; Filename: "{app}\Zukko.exe"
Name: "{group}\Zukko'ni o'chirish (uninstall)"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Zukko"; Filename: "{app}\Zukko.exe"; Tasks: desktopicon

[Messages]
WelcomeLabel1=Zukko'ga xush kelibsiz!
WelcomeLabel2=Zukko — o'zbek tilida gapiradigan, internetsiz ishlaydigan kompyuter yordamchisi.%n%nWelcome! Zukko is an offline voice assistant made for Uzbek first.%n%nDavom etish uchun Next tugmasini bosing.
FinishedHeadingLabel=Zukko tayyor!
FinishedLabel=Zukko kompyuteringizga o'rnatildi. Birinchi ishga tushirishda qisqa sozlash yo'riqnomasi ochiladi.%n%nZukko is installed. A short setup guide opens on first launch.

[Run]
Filename: "{app}\Zukko.exe"; Description: "Zukko'ni ishga tushirish"; Flags: nowait postinstall skipifsilent
