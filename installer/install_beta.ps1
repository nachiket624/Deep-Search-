param(
    [string]$InstallDir = "$env:LOCALAPPDATA\DeepSearchBeta",
    [switch]$Silent,
    [switch]$LaunchAfterInstall
)

$ErrorActionPreference = "Stop"
$AppName = "Deep Search (Beta)"
$AppVersion = "0.2.0-beta"
$Publisher = "NexaTech"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$RepoRoot = Split-Path -Parent $ScriptDir
$SourceApp = Join-Path $RepoRoot "DeepSearch"

if (-not (Test-Path $SourceApp)) {
    throw "Source folder not found: $SourceApp"
}

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "  Installing $AppName v$AppVersion" -ForegroundColor Cyan
Write-Host "  Target: $InstallDir" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# 1. Copy application files
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null
$AppTarget = Join-Path $InstallDir "DeepSearch"
if (Test-Path $AppTarget) { Remove-Item -Path $AppTarget -Recurse -Force }
Copy-Item -Path $SourceApp -Destination $AppTarget -Recurse -Force
Copy-Item -Path (Join-Path $ScriptDir "uninstall_beta.ps1") -Destination (Join-Path $InstallDir "uninstall_beta.ps1") -Force

# 2. Resolve Python 3.12 / venv interpreter
$VenvPython = Join-Path $RepoRoot ".venv\Scripts\pythonw.exe"
$PythonExe = if (Test-Path $VenvPython) { $VenvPython } else { "pythonw.exe" }
$PythonConsole = if (Test-Path (Join-Path $RepoRoot ".venv\Scripts\python.exe")) {
    Join-Path $RepoRoot ".venv\Scripts\python.exe"
} else {
    "python.exe"
}

# 3. Create GUI & Monitor launchers (GUI auto-starts background monitor)
$DefaultWatchDirs = "%USERPROFILE%\Documents;%USERPROFILE%\Desktop;%USERPROFILE%\Downloads"
$RunGuiBat = @"
@echo off
cd /d "$AppTarget"
if "%WATCH_DIRS%"=="" set "WATCH_DIRS=$DefaultWatchDirs"
powershell -NoProfile -Command "if (-not (Get-CimInstance Win32_Process | Where-Object { `$_.CommandLine -like '*DeepSearchBeta*filemonitor.py*' })) { Start-Process -FilePath '$PythonExe' -ArgumentList '\"$AppTarget\services\filemonitor.py\"' -WindowStyle Hidden }"
start "" "$PythonExe" "$AppTarget\main.py"
"@
Set-Content -Path (Join-Path $InstallDir "DeepSearch.bat") -Value $RunGuiBat -Encoding ASCII

$RunMonitorBat = @"
@echo off
cd /d "$AppTarget"
if "%WATCH_DIRS%"=="" set "WATCH_DIRS=$DefaultWatchDirs"
"$PythonConsole" "$AppTarget\services\filemonitor.py"
"@
Set-Content -Path (Join-Path $InstallDir "DeepSearch-Monitor.bat") -Value $RunMonitorBat -Encoding ASCII

$UninstallBat = @"
@echo off
powershell -NoProfile -ExecutionPolicy Bypass -File "$InstallDir\uninstall_beta.ps1"
"@
Set-Content -Path (Join-Path $InstallDir "Uninstall.bat") -Value $UninstallBat -Encoding ASCII

# 4. Create Desktop and Start Menu shortcuts
$WshShell = New-Object -ComObject WScript.Shell
$DesktopLnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Deep Search Beta.lnk"
$StartMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "Deep Search Beta"
New-Item -ItemType Directory -Path $StartMenuDir -Force | Out-Null
$StartMenuLnk = Join-Path $StartMenuDir "Deep Search Beta.lnk"
$UninstallLnk = Join-Path $StartMenuDir "Uninstall Deep Search Beta.lnk"

foreach ($lnkPath in @($DesktopLnk, $StartMenuLnk)) {
    $sc = $WshShell.CreateShortcut($lnkPath)
    $sc.TargetPath = Join-Path $InstallDir "DeepSearch.bat"
    $sc.WorkingDirectory = $AppTarget
    $sc.WindowStyle = 7
    $sc.Description = "$AppName v$AppVersion"
    $sc.Save()
}

$usc = $WshShell.CreateShortcut($UninstallLnk)
$usc.TargetPath = Join-Path $InstallDir "Uninstall.bat"
$usc.WorkingDirectory = $InstallDir
$usc.Description = "Uninstall $AppName"
$usc.Save()

# 5. Register in Windows Add/Remove Programs (HKCU)
$RegPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DeepSearchBeta"
New-Item -Path $RegPath -Force | Out-Null
Set-ItemProperty -Path $RegPath -Name "DisplayName" -Value $AppName
Set-ItemProperty -Path $RegPath -Name "DisplayVersion" -Value $AppVersion
Set-ItemProperty -Path $RegPath -Name "Publisher" -Value $Publisher
Set-ItemProperty -Path $RegPath -Name "InstallLocation" -Value $InstallDir
Set-ItemProperty -Path $RegPath -Name "UninstallString" -Value "powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$InstallDir\uninstall_beta.ps1`""
Set-ItemProperty -Path $RegPath -Name "NoModify" -Value 1 -Type DWord
Set-ItemProperty -Path $RegPath -Name "NoRepair" -Value 1 -Type DWord

Write-Host "`n[OK] $AppName installed successfully!" -ForegroundColor Green
Write-Host "  - App Dir:    $InstallDir"
Write-Host "  - Shortcuts:  Desktop & Start Menu"
Write-Host "  - Registry:   $RegPath"

if ($LaunchAfterInstall) {
    Start-Process -FilePath (Join-Path $InstallDir "DeepSearch.bat") -WindowStyle Hidden
}
