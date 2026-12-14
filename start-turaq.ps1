# Starts Turaq locally: PostgreSQL in Docker, the API on :8000, the web app on :5173.
# Usage: .\start-turaq.ps1   starts everything with the made-up demo catalogue (-NoSeed to skip it).
# -SeedDemo is still accepted and does nothing extra.
# Stop with .\stop-turaq.ps1. Needs Docker Desktop, uv and Node.js 22+.
param([switch]$SeedDemo, [switch]$NoSeed)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$run = Join-Path $root '.run'
New-Item -ItemType Directory -Force $run | Out-Null

function Test-Url($url) {
    try { (Invoke-WebRequest -UseBasicParsing -TimeoutSec 3 $url).StatusCode -eq 200 } catch { $false }
}
function Wait-Url($url, $name) {
    foreach ($i in 1..60) { if (Test-Url $url) { return }; Start-Sleep 1 }
    throw "$name did not answer at $url. See the log files in $run"
}
function Invoke-Step($dir, $exe, $arguments) {
    # Tools report progress on stderr; failures are detected by exit code instead.
    $ErrorActionPreference = 'Continue'
    Push-Location (Join-Path $root $dir)
    try { & $exe @arguments; if ($LASTEXITCODE -ne 0) { throw "$exe $arguments failed" } }
    finally { Pop-Location }
}

foreach ($tool in 'docker', 'uv', 'npm') {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool is not installed or not on PATH" }
}
cmd /c "docker info >nul 2>&1"
if ($LASTEXITCODE -ne 0) { throw 'Docker is not running. Start Docker Desktop and retry.' }

# Database: reuse the dev container, create it the first time.
$exists = docker ps -a --filter 'name=^turaq-pg$' --format '{{.Names}}'
if (-not $exists) {
    docker run -d --name turaq-pg -e POSTGRES_USER=turaq -e POSTGRES_PASSWORD=turaq-local -e POSTGRES_DB=turaq -p 55432:5432 postgres:17-alpine | Out-Null
} else { docker start turaq-pg | Out-Null }
foreach ($i in 1..30) { cmd /c "docker exec turaq-pg pg_isready -U turaq >nul 2>&1"; if ($LASTEXITCODE -eq 0) { break }; Start-Sleep 1 }

# A random signing key, created once per machine and kept out of Git (.run/ is ignored).
$keyFile = Join-Path $run 'jwt.key'
if (-not (Test-Path $keyFile)) {
    $bytes = New-Object byte[] 32
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    [Convert]::ToBase64String($bytes) | Out-File -Encoding ascii $keyFile
}
$env:TURAQ_JWT_SECRET = (Get-Content $keyFile).Trim()
$env:TURAQ_DATABASE_URL = 'postgresql+psycopg://turaq:turaq-local@localhost:55432/turaq'
$env:TURAQ_API_PROXY_TARGET = 'http://127.0.0.1:8000'

Invoke-Step 'backend' 'uv' @('sync', '--frozen')
Invoke-Step 'backend' 'uv' @('run', 'alembic', 'upgrade', 'head')
# Install web dependencies on the first run and again whenever the lock file changes.
$lock = Join-Path $root 'frontend\package-lock.json'
$installed = Join-Path $root 'frontend\node_modules\.package-lock.json'
if (-not (Test-Path $installed) -or (Get-Item $lock).LastWriteTime -gt (Get-Item $installed).LastWriteTime) {
    Invoke-Step 'frontend' 'npm' @('ci')
}

if (-not (Test-Url 'http://127.0.0.1:8000/healthz')) {
    $api = Start-Process uv -ArgumentList 'run', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000' `
        -WorkingDirectory (Join-Path $root 'backend') -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $run 'api.log') -RedirectStandardError (Join-Path $run 'api.err.log')
    $api.Id | Out-File -Encoding ascii (Join-Path $run 'api.pid')
}
Wait-Url 'http://127.0.0.1:8000/readyz' 'API'

# The worker sends queued notifications; it serves no port, so the recorded process is the check.
$workerPid = Join-Path $run 'worker.pid'
if (-not ((Test-Path $workerPid) -and (Get-Process -Id ([int](Get-Content $workerPid)) -ErrorAction SilentlyContinue))) {
    $worker = Start-Process uv -ArgumentList 'run', 'python', '-m', 'app.worker' `
        -WorkingDirectory (Join-Path $root 'backend') -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $run 'worker.log') -RedirectStandardError (Join-Path $run 'worker.err.log')
    $worker.Id | Out-File -Encoding ascii $workerPid
}

if (-not (Test-Url 'http://localhost:5173')) {
    $web = Start-Process cmd -ArgumentList '/c', 'npm run dev' -WorkingDirectory (Join-Path $root 'frontend') `
        -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $run 'web.log') -RedirectStandardError (Join-Path $run 'web.err.log')
    $web.Id | Out-File -Encoding ascii (Join-Path $run 'web.pid')
}
Wait-Url 'http://localhost:5173' 'Web app'

# Safe on every start: only missing demo listings are added.
if (-not $NoSeed) { Invoke-Step 'backend' 'uv' @('run', 'python', '-m', 'app.demo_seed') }

Write-Host ''
Write-Host 'Turaq is running'
Write-Host '  Web app : http://localhost:5173   (register as a lister or a renter on the sign-up page)'
Write-Host '  API docs: http://localhost:8000/docs'
Write-Host '  Stop    : .\stop-turaq.ps1'
