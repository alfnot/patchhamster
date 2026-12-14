; PatchHamster for Windows: the installer, made with Inno Setup 7 - Aufgabe 696
; (V5 of Bericht 689; decisions D-8, D-95, D-96, D-111).
;
; NOT COMPILED: written under Linux, nothing here has run yet. The first
; build under Windows is the run L2 (doku/messung-aufgabe696/).
;
; bauen.sh compiles it under Git Bash after the build and its checks, with
;   ISCC.exe /DVersion=<version> /DWurzel=<top folder of the clone>
;            /DSymbol=<PatchHamster.ico> /DLaufzeitMajor=<n> /DLaufzeitMinor=<n>
;            /DLaufzeitBld=<n> /DLaufzeitRbld=<n> PatchHamster.iss
; (the four Laufzeit... are the least version of the Microsoft runtime,
; Aufgabe 698 - see below).
; Inno Setup 7 is needed: SetupArchitecture is new in version 7, and
; Inno Setup 6 stops at it.
;
; What it installs: the folder build\einfrieren\dist\PatchHamster as
; pyinstaller built it, and beside PatchHamster.exe the licence of the
; project (LICENSE) and a copy of the licence texts of the parts
; (THIRD-PARTY-LICENSES, from _internal) - decision F-3 Windows (a) on
; Bericht 678. LICENSE is also the licence page of the installer (D-8).
;
; For the user who installs it, without the rights of an administrator
; (PrivilegesRequired=lowest; decision of 2026-11-17 on Bericht 696, F-1 (a)):
; into %LOCALAPPDATA%\Programs\PatchHamster, the entry in the start menu of
; that user only.
;
; It writes nothing under Software\g1patchhamster (Bericht 689, B-8): the
; program keeps its settings there, and a backup takes that key along.
; Uninstalling removes what was installed; the index and the settings of
; PatchHamster stay, as on Linux and the Mac.
;
; The Microsoft runtime (D-96; decision of 2026-11-17 on Bericht 696, F-1
; (a)): the build leaves its DLLs out (PatchHamster.spec), so the PC needs
; the Visual C++ runtime (x64). After installing, [Code] below looks for it
; at the key Microsoft names. Is it there and recent enough, nothing more
; happens. Is it missing, or older than the least version (decision of
; 2026-11-18 on Bericht 697, F-1 (b), Aufgabe 698), the installer says so -
; when older: PatchHamster may not start with it - and offers to download
; vc_redist.x64.exe from aka.ms and start it with /install /passive
; /norestart - Windows then asks for the consent of an administrator (on
; an account without administrator rights, for that administrator's
; password). vc_redist needs those rights (Microsoft Learn, "Redistribute
; Visual C++ Files"); consent or password: "How User Account Control
; works" (Aufgabe 700, decision of 2026-11-18 on Bericht 699, F-2 (a)).
; Without internet, after No, or when the runtime is still missing
; or too old afterwards, it shows the link.
; PatchHamster is installed in every case; the sentence says that it does not
; start without the runtime. DIFFERS FROM D-96: not in the background but
; with the question of Windows (the account need not be an administrator).
; A silent install (/SILENT, /VERYSILENT) asks nothing and only writes to
; the log.
;
; The least version (Aufgabe 698): Microsoft asks for a runtime "at least as
; recent as the build tools used to build your app" (Microsoft Learn,
; "Latest Supported Visual C++ Redistributable Downloads"). PatchHamster.spec
; takes the highest file version of the DLLs of the runtime it leaves out
; (PySide6 6.12.0: 14.44.35211.0), bauen.sh passes its four parts. [Code]
; compares them with Major, Minor, Bld and Rbld at the key. The installed
; and the least version go into the setup log (SetupLogging=yes: always, in
; %TEMP%, a name from the date).

#ifndef Version
  #error Version is missing: bauen.sh calls ISCC.exe with /DVersion=...
#endif
#ifndef Wurzel
  #error Wurzel is missing: bauen.sh calls ISCC.exe with /DWurzel=...
#endif
#ifndef Symbol
  #error Symbol is missing: bauen.sh calls ISCC.exe with /DSymbol=...
#endif
#ifndef LaufzeitMajor
  #error LaufzeitMajor is missing: bauen.sh calls ISCC.exe with /DLaufzeitMajor=...
#endif
#ifndef LaufzeitMinor
  #error LaufzeitMinor is missing: bauen.sh calls ISCC.exe with /DLaufzeitMinor=...
#endif
#ifndef LaufzeitBld
  #error LaufzeitBld is missing: bauen.sh calls ISCC.exe with /DLaufzeitBld=...
#endif
#ifndef LaufzeitRbld
  #error LaufzeitRbld is missing: bauen.sh calls ISCC.exe with /DLaufzeitRbld=...
#endif

[Setup]
; Chosen once in Aufgabe 696 and kept: Windows finds an installed
; PatchHamster by it, for updates and for uninstalling.
AppId={{0AF62148-3306-44E5-9CDE-7D94BFF54E87}
AppName=PatchHamster
AppVersion={#Version}
DefaultDirName={autopf}\PatchHamster
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
SetupArchitecture=x64
LicenseFile={#Wurzel}\LICENSE
SetupIconFile={#Symbol}
UninstallDisplayIcon={app}\PatchHamster.exe
OutputDir={#Wurzel}\build\einfrieren\dist
OutputBaseFilename=PatchHamster-{#Version}-setup
WizardStyle=modern
Compression=lzma2
SolidCompression=yes
; Always a setup log, so that the versions of the runtime are written down
; (Aufgabe 698).
SetupLogging=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Files]
Source: "{#Wurzel}\build\einfrieren\dist\PatchHamster\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "{#Wurzel}\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#Wurzel}\build\einfrieren\dist\PatchHamster\_internal\THIRD-PARTY-LICENSES\*"; DestDir: "{app}\THIRD-PARTY-LICENSES"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\PatchHamster"; Filename: "{app}\PatchHamster.exe"

[Run]
Filename: "{app}\PatchHamster.exe"; Description: "{cm:LaunchProgram,PatchHamster}"; Flags: nowait postinstall skipifsilent

[CustomMessages]
english.RuntimeMissing=The Microsoft Visual C++ Runtime (x64) is not installed on this PC. PatchHamster does not start without it.%n%nDownload it from Microsoft now and install it? Windows will then ask for the consent of an administrator (on an account without administrator rights, for that administrator's password).
english.RuntimeTooOld=The Microsoft Visual C++ Runtime (x64) on this PC is too old: version %1, PatchHamster needs at least %2. PatchHamster may not start with it.%n%nDownload the current runtime from Microsoft now and install it? Windows will then ask for the consent of an administrator (on an account without administrator rights, for that administrator's password).
english.RuntimeLink=PatchHamster is installed, but it does not start without the Microsoft Visual C++ Runtime (x64).%n%nInstall the runtime from Microsoft; this needs the consent of an administrator (on an account without administrator rights, that administrator's password):%n%1
english.RuntimeLinkOld=PatchHamster is installed, but the Microsoft Visual C++ Runtime (x64) on this PC is too old (version %1, at least %2 needed); PatchHamster may not start with it.%n%nInstall the current runtime from Microsoft; this needs the consent of an administrator (on an account without administrator rights, that administrator's password):%n%3
german.RuntimeMissing=Die Microsoft Visual C++ Runtime (x64) ist auf diesem PC nicht installiert. Ohne sie startet PatchHamster nicht.%n%nJetzt bei Microsoft herunterladen und installieren? Windows fragt dann nach der Zustimmung eines Administrators (bei einem Konto ohne Administratorrechte nach dessen Passwort).
german.RuntimeTooOld=Die Microsoft Visual C++ Runtime (x64) auf diesem PC ist zu alt: Fassung %1, PatchHamster braucht mindestens %2. Damit startet PatchHamster vielleicht nicht.%n%nJetzt die aktuelle Laufzeit bei Microsoft herunterladen und installieren? Windows fragt dann nach der Zustimmung eines Administrators (bei einem Konto ohne Administratorrechte nach dessen Passwort).
german.RuntimeLink=PatchHamster ist installiert, startet aber ohne die Microsoft Visual C++ Runtime (x64) nicht.%n%nInstallieren Sie die Laufzeit von Microsoft; dafür braucht es die Zustimmung eines Administrators (bei einem Konto ohne Administratorrechte dessen Passwort):%n%1
german.RuntimeLinkOld=PatchHamster ist installiert, aber die Microsoft Visual C++ Runtime (x64) auf diesem PC ist zu alt (Fassung %1, nötig ist mindestens %2); damit startet PatchHamster vielleicht nicht.%n%nInstallieren Sie die aktuelle Laufzeit von Microsoft; dafür braucht es die Zustimmung eines Administrators (bei einem Konto ohne Administratorrechte dessen Passwort):%n%3

[Code]
const
  { Where Microsoft keeps the version of the installed runtime (Microsoft
    Learn, "Redistribute Visual C++ Files", "Install the redistributable
    packages"): as the string Version and as the numbers Major, Minor, Bld
    and Rbld; read in both views of the registry. }
  RuntimeKey = 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64';
  { The permanent link to the latest x64 runtime (Microsoft Learn, "Latest
    Supported Visual C++ Redistributable Downloads"). }
  RuntimeUrl = 'https://aka.ms/vc14/vc_redist.x64.exe';
  RuntimeFile = 'vc_redist.x64.exe';
  RuntimeParams = '/install /passive /norestart';
  { The least version, from bauen.sh: the highest file version of the DLLs
    of the runtime the build left out (PatchHamster.spec, Aufgabe 698). }
  LeastMajor = {#LaufzeitMajor};
  LeastMinor = {#LaufzeitMinor};
  LeastBld = {#LaufzeitBld};
  LeastRbld = {#LaufzeitRbld};
  LeastText = '{#LaufzeitMajor}.{#LaufzeitMinor}.{#LaufzeitBld}.{#LaufzeitRbld}';

function RuntimeVersion(): String;
begin
  Result := '';
  if not RegQueryStringValue(HKLM64, RuntimeKey, 'Version', Result) then
    if not RegQueryStringValue(HKLM32, RuntimeKey, 'Version', Result) then
      Result := '';
end;

{ Major, Minor, Bld and Rbld, from the view in which Version was found. }
function RuntimeParts(var Major, Minor, Bld, Rbld: Cardinal): Boolean;
var
  Version: String;
begin
  if RegQueryStringValue(HKLM64, RuntimeKey, 'Version', Version) then
    Result := RegQueryDWordValue(HKLM64, RuntimeKey, 'Major', Major)
      and RegQueryDWordValue(HKLM64, RuntimeKey, 'Minor', Minor)
      and RegQueryDWordValue(HKLM64, RuntimeKey, 'Bld', Bld)
      and RegQueryDWordValue(HKLM64, RuntimeKey, 'Rbld', Rbld)
  else
    Result := RegQueryDWordValue(HKLM32, RuntimeKey, 'Major', Major)
      and RegQueryDWordValue(HKLM32, RuntimeKey, 'Minor', Minor)
      and RegQueryDWordValue(HKLM32, RuntimeKey, 'Bld', Bld)
      and RegQueryDWordValue(HKLM32, RuntimeKey, 'Rbld', Rbld);
end;

{ Is Major.Minor.Bld.Rbld at least LeastMajor.LeastMinor.LeastBld.LeastRbld?
  Part by part, the first part that differs decides. }
function RecentEnough(Major, Minor, Bld, Rbld: Cardinal): Boolean;
begin
  if Major <> LeastMajor then
    Result := Major > LeastMajor
  else if Minor <> LeastMinor then
    Result := Minor > LeastMinor
  else if Bld <> LeastBld then
    Result := Bld > LeastBld
  else
    Result := Rbld >= LeastRbld;
end;

{ 'missing', 'old' or 'recent'; Installed is the string Version as Microsoft
  writes it (empty when missing). Version there but its numbers not: the
  version cannot be told, and the runtime counts as too old. }
function RuntimeState(var Installed: String): String;
var
  Major, Minor, Bld, Rbld: Cardinal;
  Parts: String;
begin
  Installed := RuntimeVersion();
  Parts := 'not read';
  if Installed = '' then
    Result := 'missing'
  else if not RuntimeParts(Major, Minor, Bld, Rbld) then
    Result := 'old'
  else
  begin
    Parts := IntToStr(Major) + '.' + IntToStr(Minor) + '.' + IntToStr(Bld) + '.' + IntToStr(Rbld);
    if RecentEnough(Major, Minor, Bld, Rbld) then
      Result := 'recent'
    else
      Result := 'old';
  end;
  Log('Microsoft runtime: Version ''' + Installed + ''', Major.Minor.Bld.Rbld ' + Parts
      + ', least ' + LeastText + ': ' + Result);
end;

procedure ShowRuntimeLink(const State, Installed: String);
begin
  Log('Microsoft runtime: link shown, ' + RuntimeUrl);
  if WizardSilent then
    exit;
  if State = 'old' then
    MsgBox(FmtMessage(CustomMessage('RuntimeLinkOld'), [Installed, LeastText, RuntimeUrl]), mbInformation, MB_OK)
  else
    MsgBox(FmtMessage(CustomMessage('RuntimeLink'), [RuntimeUrl]), mbInformation, MB_OK);
end;

procedure CheckRuntime();
var
  ResultCode: Integer;
  State, Installed, Question: String;
begin
  State := RuntimeState(Installed);
  if State = 'recent' then
    exit;
  if State = 'old' then
    Question := FmtMessage(CustomMessage('RuntimeTooOld'), [Installed, LeastText])
  else
    Question := CustomMessage('RuntimeMissing');
  if WizardSilent then
    exit;
  if MsgBox(Question, mbConfirmation, MB_YESNO) <> IDYES then
  begin
    ShowRuntimeLink(State, Installed);
    exit;
  end;
  try
    DownloadTemporaryFile(RuntimeUrl, RuntimeFile, '', nil);
  except
    Log('Microsoft runtime: download failed: ' + GetExceptionMessage);
    ShowRuntimeLink(State, Installed);
    exit;
  end;
  if Exec(ExpandConstant('{tmp}\' + RuntimeFile), RuntimeParams, '', SW_SHOW,
          ewWaitUntilTerminated, ResultCode) then
    Log('Microsoft runtime: vc_redist.x64.exe ended with ' + IntToStr(ResultCode))
  else
    Log('Microsoft runtime: vc_redist.x64.exe did not start: ' + SysErrorMessage(ResultCode));
  State := RuntimeState(Installed);
  if State <> 'recent' then
    ShowRuntimeLink(State, Installed);
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  { After the files are in place: PatchHamster is installed in every case. }
  if CurStep = ssPostInstall then
    CheckRuntime();
end;
