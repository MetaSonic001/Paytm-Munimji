# Public demo URL for Munimji: everything runs on this laptop, one Cloudflare Tunnel on :3000 serves it all.
#   web (Next, production)  /  /app (merchant app, web build)  /soundbox  /q  /console  /demo  /chats
#   and proxies /api /ws /static /mcp to the backend on :8000 (web/next.config.ts rewrites).
# Usage:  ./deploy.ps1                 build app + web, start backend, web and a quick tunnel (*.trycloudflare.com,
#                                      no account; the URL changes every time the tunnel restarts)
#         ./deploy.ps1 -SkipBuild      reuse the last builds (faster restart)
#         ./deploy.ps1 -Tunnel munimji -Hostname munimji.example.com
#                                      fixed URL on your own domain via a named tunnel. One-time setup:
#                                        cloudflared tunnel login
#                                        cloudflared tunnel create munimji
#                                        cloudflared tunnel route dns munimji munimji.example.com
param([switch]$SkipBuild, [string]$Tunnel = "", [string]$Hostname = "")
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

function Test-Port($p) { try { (New-Object Net.Sockets.TcpClient).Connect("127.0.0.1", $p); $true } catch { $false } }

# 1) backend
if (Test-Port 8000) { Write-Host "Backend already running on :8000" }
else {
  Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; python app.py"
  Write-Host "Starting backend (first start loads the models, ~30-60 s)..."
}

# 2) merchant app web build -> web/public/app
if (-not $SkipBuild) {
  Push-Location "$root\mobile"
  npx expo export --platform web --output-dir dist-web --clear
  if ($LASTEXITCODE) { throw "expo export failed" }
  Pop-Location
  $dst = "$root\web\public\app"
  if (Test-Path $dst) { Remove-Item -Recurse -Force $dst -Confirm:$false }
  Copy-Item -Recurse "$root\mobile\dist-web" $dst
}

# 3) web, production mode (a dev server is slow and exposes hot reload to the internet)
if (Test-Port 3000) { throw "Port 3000 is busy. Stop the 'next dev' / web window first, then run this again." }
Push-Location "$root\web"
if (-not $SkipBuild -or -not (Test-Path .next\BUILD_ID)) { npx next build; if ($LASTEXITCODE) { throw "next build failed" } }
Pop-Location
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\web'; npx next start -p 3000"

# 4) Cloudflare Tunnel (+ keep this laptop awake while the window is open; no system settings are changed)
$metrics = "127.0.0.1:20245"
$cf = if ($Tunnel) { "cloudflared tunnel --metrics $metrics run --url http://localhost:3000 $Tunnel" }
      else { "cloudflared tunnel --metrics $metrics --url http://localhost:3000" }
$awake = 'Add-Type -Name P -Namespace W -MemberDefinition ''[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint f);''; [W.P]::SetThreadExecutionState(0x80000003) | Out-Null'
Start-Process powershell -ArgumentList "-NoExit", "-Command", "$awake; $cf"

# 5) print the public URL (a quick tunnel reports its random hostname on the metrics endpoint)
$u = $null
if ($Hostname) { $u = "https://$Hostname" }
else {
  for ($i = 0; $i -lt 40; $i++) {
    Start-Sleep -Seconds 1
    try { $h = (Invoke-RestMethod "http://$metrics/quicktunnel").hostname; if ($h) { $u = "https://$h"; break } } catch {}
  }
}
if ($u) {
  Write-Host "`nPUBLIC URL:  $u" -ForegroundColor Green
  Write-Host "  Merchant app  $u/app"
  Write-Host "  Soundbox      $u/soundbox"
  Write-Host "  Scan & Pay    $u/q"
  Write-Host "  Console       $u/console"
  Write-Host "  Presenter     $u/demo"
  Write-Host "Keep the laptop plugged in and online; closing the cloudflared window takes the URL down."
} else { Write-Host "Tunnel did not report a URL yet: check the cloudflared window." -ForegroundColor Yellow }
