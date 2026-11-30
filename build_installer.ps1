# Build a professional Windows Installer: dist\PCB_RF_Studio_Setup.exe
# Requires: PyInstaller (installed) + Inno Setup 6 (free: winget install JRSoftware.InnoSetup)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

# Probe for PyInstaller without letting stderr abort the script (Windows PowerShell 5.1 + "Stop")
$prevEap = $ErrorActionPreference
$ErrorActionPreference = "Continue"
python -c "import PyInstaller" *> $null
$hasPyInstaller = ($LASTEXITCODE -eq 0)
$ErrorActionPreference = $prevEap
if (-not $hasPyInstaller) {
    Write-Host "Installing PyInstaller..." -ForegroundColor Cyan
    pip install pyinstaller
}

# Locate Inno Setup compiler (ISCC.exe)
$iscc = $null
$cmd = Get-Command iscc -ErrorAction SilentlyContinue
if ($cmd) {
    $iscc = $cmd.Source
} else {
    foreach ($p in @(
        "C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        "C:\Program Files\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    )) {
        if (Test-Path $p) { $iscc = $p; break }
    }
}

if (-not $iscc) {
    Write-Host "Inno Setup 6 not found. Install it once with:" -ForegroundColor Yellow
    Write-Host "    winget install JRSoftware.InnoSetup" -ForegroundColor White
    Write-Host "Then close/reopen PowerShell and run .\build_installer.ps1 again!" -ForegroundColor Yellow
    exit 1
}

Write-Host "[1/2] Building fast --onedir app bundle (dist\PCB_RF_Studio)..." -ForegroundColor Green
pyinstaller --noconfirm --clean pcb_studio_installer.spec

Write-Host "[2/2] Packaging Windows Installer (dist\PCB_RF_Studio_Setup.exe)..." -ForegroundColor Green
& $iscc "installer.iss"

$setup = Join-Path $PSScriptRoot "dist\PCB_RF_Studio_Setup.exe"
if (Test-Path $setup) {
    $mb = [math]::Round((Get-Item $setup).Length / 1MB, 1)
    Write-Host ""
    Write-Host "DONE! Built Windows Installer: $setup ($mb MB)" -ForegroundColor Green
    Write-Host "Double-click it to test, then upload PCB_RF_Studio_Setup.exe to GitHub Releases!" -ForegroundColor Cyan
}
