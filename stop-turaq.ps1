# Stops only what start-turaq.ps1 started: the recorded API, worker and web processes and the turaq-pg container.
$run = Join-Path $PSScriptRoot '.run'
foreach ($name in 'web', 'worker', 'api') {
    $pidFile = Join-Path $run "$name.pid"
    if (Test-Path $pidFile) {
        $id = [int](Get-Content $pidFile)
        if (Get-Process -Id $id -ErrorAction SilentlyContinue) {
            cmd /c "taskkill /PID $id /T /F >nul 2>&1"
            Write-Host "stopped $name (PID $id)"
        }
        Remove-Item $pidFile
    }
}
cmd /c "docker stop turaq-pg >nul 2>&1"
if ($LASTEXITCODE -eq 0) { Write-Host 'stopped database container turaq-pg (data is kept)' }
