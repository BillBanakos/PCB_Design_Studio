# Build standalone Windows executable: dist\PCB_RF_Studio.exe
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

Write-Host "Building lean standalone PCB_RF_Studio.exe..." -ForegroundColor Green
pyinstaller --noconfirm --clean pcb_studio.spec

$exe = Join-Path $PSScriptRoot "dist\PCB_RF_Studio.exe"
if (Test-Path $exe) {
    $mb = [math]::Round((Get-Item $exe).Length / 1MB, 1)
    Write-Host "DONE! Built $exe ($mb MB)" -ForegroundColor Green
}
