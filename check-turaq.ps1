# Read-only health check of the local setup. Changes nothing.
function Show($name, $ok, $hint) {
    if ($ok) { Write-Host "OK    $name" } else { Write-Host "FAIL  $name  -> $hint"; $script:failed = $true }
}
function Test-Url($url) {
    try { (Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 $url).StatusCode -eq 200 } catch { $false }
}
$failed = $false
foreach ($tool in 'docker', 'uv', 'npm') {
    Show "$tool installed" ([bool](Get-Command $tool -ErrorAction SilentlyContinue)) "install $tool"
}
cmd /c "docker info >nul 2>&1"; Show 'Docker running' ($LASTEXITCODE -eq 0) 'start Docker Desktop'
Show 'database container' ((docker ps --filter 'name=^turaq-pg$' --format '{{.Names}}' 2>$null) -eq 'turaq-pg') '.\start-turaq.ps1'
Show 'API ready (:8000)' (Test-Url 'http://127.0.0.1:8000/readyz') '.\start-turaq.ps1, then read .run\api.err.log'
Show 'web app (:5173)' (Test-Url 'http://localhost:5173') '.\start-turaq.ps1, then read .run\web.err.log'
if ($failed) { exit 1 }
