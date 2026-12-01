$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath "frontend\dist\index.html")) {
    Push-Location frontend
    npm.cmd install
    npm.cmd run build
    Pop-Location
}
pyinstaller --clean --noconfirm --onefile --noconsole --name Yujian --add-data "frontend/dist;frontend/dist" app.py
Copy-Item -LiteralPath "dist\Yujian.exe" -Destination "舆见.exe" -Force
Write-Host "已生成：$PSScriptRoot\舆见.exe"
