param(
    [string]$InstallDir = "$env:LOCALAPPDATA\DeepSearchBeta",
    [switch]$RemoveUserData
)

$ErrorActionPreference = "Stop"
$AppName = "Deep Search (Beta)"

Write-Host "==========================================" -ForegroundColor Yellow
Write-Host "  Uninstalling $AppName" -ForegroundColor Yellow
Write-Host "==========================================" -ForegroundColor Yellow

# 0. Stop any running DeepSearchBeta processes (GUI or background monitor)
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue |
    Where-Object { $_.CommandLine -like "*DeepSearchBeta*" } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

# 1. Remove Desktop and Start Menu shortcuts
$DesktopLnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Deep Search Beta.lnk"
$StartMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "Deep Search Beta"
if (Test-Path $DesktopLnk) { Remove-Item -Path $DesktopLnk -Force }
if (Test-Path $StartMenuDir) { Remove-Item -Path $StartMenuDir -Recurse -Force }

# 2. Remove Windows Add/Remove Programs registry entry
$RegPath = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\DeepSearchBeta"
if (Test-Path $RegPath) { Remove-Item -Path $RegPath -Recurse -Force }

# 3. Optionally remove SQLite DB & user preferences
if ($RemoveUserData) {
    $UserDataDir = Join-Path $env:APPDATA "NexaTech\Deep Search"
    if (Test-Path $UserDataDir) { Remove-Item -Path $UserDataDir -Recurse -Force }
    foreach ($f in @(".myapp_theme.json", ".myapp_bookmarks.json")) {
        $p = Join-Path $HOME $f
        if (Test-Path $p) { Remove-Item -Path $p -Force }
    }
}

# 4. Remove installed application directory
if (Test-Path $InstallDir) {
    Remove-Item -Path $InstallDir -Recurse -Force
}

Write-Host "[OK] $AppName uninstalled cleanly." -ForegroundColor Green
