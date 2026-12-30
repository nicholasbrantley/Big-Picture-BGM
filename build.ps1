$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot

try {
    uv run --locked python -m PyInstaller --noconfirm --onefile --noconsole `
        --hidden-import pystray._win32 `
        --add-data "assets\tray_icon.png;assets" `
        --icon "assets\tray_icon.png" `
        --name BigPictureBGM `
        bigpicture_bgm.pyw

    if ($LASTEXITCODE -ne 0) {
        throw "Build failed with exit code $LASTEXITCODE"
    }

    Write-Host "Built dist\BigPictureBGM.exe"
}
finally {
    Pop-Location
}