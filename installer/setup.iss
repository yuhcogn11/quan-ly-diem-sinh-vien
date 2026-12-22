; =============================================================================
; Kịch bản Inno Setup 6 tạo bộ cài đặt setup.exe cho ứng dụng Quản lý điểm SV
; Trước khi biên dịch file này, chạy build_installer.bat (hoặc PyInstaller) để
; sinh thư mục dist\QuanLyDiemSinhVien\.
; Kết quả xuất ra: installer\Output\setup.exe
; =============================================================================

#define MyAppName "Quản lý điểm thi sinh viên"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Nhóm BTL Python - Đại học Thăng Long"
#define MyAppExeName "QuanLyDiemSinhVien.exe"

[Setup]
AppId={{8D6E4A72-5C9B-4F31-9B18-20261230TLU6}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\QuanLyDiemSinhVien
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
; Cho phép cài không cần quyền Administrator trên máy phòng lab của trường
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
OutputDir=Output
OutputBaseFilename=setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo biểu tượng ngoài màn hình Desktop"; GroupDescription: "Biểu tượng truy cập nhanh:"; Flags: checkedonce

[Files]
Source: "..\dist\QuanLyDiemSinhVien\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "server_config.ini"; DestDir: "{app}"; Flags: onlyifdoesntexist

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Cấu hình địa chỉ Server (server_config.ini)"; Filename: "{app}\server_config.ini"
Name: "{group}\Gỡ cài đặt {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Mở ứng dụng {#MyAppName} ngay sau khi cài xong"; Flags: nowait postinstall skipifsilent
