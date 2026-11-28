# Starts everything for the Munimji demo in separate windows.
# 1) backend (API + MCP + embedded Postgres) :8000  2) web (Soundbox/pay/console) :3000  3) Expo :8081
$root = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; python app.py"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\web'; if (!(Test-Path .next\BUILD_ID)) { npx next build }; npx next start -H 0.0.0.0 -p 3000"
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\mobile'; npx expo start --lan"
Write-Host "Backend http://localhost:8000  |  Soundbox http://localhost:3000/soundbox  |  Console http://localhost:3000/console"
Write-Host "Phone: open Expo Go and scan the QR in the Expo window (same Wi-Fi)."
