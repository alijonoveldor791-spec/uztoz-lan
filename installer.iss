#ifndef Role
  #define Role "Student"
#endif
[Setup]
AppId=UstozLAN{#Role}
AppName=Ustoz LAN {#Role}
AppVersion=0.3.1
DefaultDirName={autopf}\Ustoz LAN {#Role}
PrivilegesRequired=admin
OutputDir=installers
OutputBaseFilename=UstozLAN-{#Role}-Setup
Uninstallable=yes
WizardStyle=modern
CloseApplications=yes

[Files]
Source: "dist\UstozLAN-{#Role}.exe"; DestDir: "{app}"; Flags: ignoreversion
#if Role == "Student"
Source: "browser-extension\*"; DestDir: "{app}\browser-extension"; Flags: ignoreversion recursesubdirs createallsubdirs
#endif

[Icons]
Name: "{commondesktop}\Ustoz LAN {#Role}"; Filename: "{app}\UstozLAN-{#Role}.exe"
Name: "{commonprograms}\Ustoz LAN {#Role}"; Filename: "{app}\UstozLAN-{#Role}.exe"

#if Role == "Teacher"
[Run]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""Ustoz LAN Teacher HTTPS"" dir=in action=allow program=""{app}\UstozLAN-Teacher.exe"" protocol=TCP localport=8765 profile=private"; Flags: runhidden waituntilterminated
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall add rule name=""Ustoz LAN Teacher Discovery"" dir=in action=allow program=""{app}\UstozLAN-Teacher.exe"" protocol=UDP localport=38765 profile=private"; Flags: runhidden waituntilterminated
[UninstallRun]
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Ustoz LAN Teacher HTTPS"" program=""{app}\UstozLAN-Teacher.exe"""; Flags: runhidden
Filename: "{sys}\netsh.exe"; Parameters: "advfirewall firewall delete rule name=""Ustoz LAN Teacher Discovery"" program=""{app}\UstozLAN-Teacher.exe"""; Flags: runhidden
#endif
