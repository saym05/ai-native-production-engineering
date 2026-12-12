# Runs the same gates as CI. Usage: .\run-tests.ps1   (add -E2E for the browser test)
param([switch]$E2E)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$results = @()
function Invoke-Gate($dir, $title, $exe, $arguments) {
    Write-Host "== $title"
    Push-Location (Join-Path $root $dir)
    try { & $exe @arguments; $ok = ($LASTEXITCODE -eq 0) } finally { Pop-Location }
    $script:results += [pscustomobject]@{ Gate = $title; Result = $(if ($ok) { 'PASS' } else { 'FAIL' }) }
}
cmd /c "docker start turaq-pg >nul 2>&1"
if ($LASTEXITCODE -ne 0) { throw 'Database container turaq-pg not found. Run .\start-turaq.ps1 once first.' }
foreach ($i in 1..30) { cmd /c "docker exec turaq-pg pg_isready -U turaq >nul 2>&1"; if ($LASTEXITCODE -eq 0) { break }; Start-Sleep 1 }
cmd /c "docker exec turaq-pg psql -U turaq -c ""CREATE DATABASE turaq_test"" >nul 2>&1"   # fails harmlessly if it exists

Invoke-Gate 'backend' 'backend lint' 'uv' @('run', 'ruff', 'check', '.')
Invoke-Gate 'backend' 'backend types' 'uv' @('run', 'mypy', 'app')
Invoke-Gate 'backend' 'backend tests' 'uv' @('run', 'pytest', '-q')
Invoke-Gate 'orchestrator' 'orchestrator tests' 'uv' @('run', 'pytest', '-q')
Invoke-Gate 'frontend' 'frontend lint' 'npm' @('run', 'lint')
Invoke-Gate 'frontend' 'frontend types' 'npm' @('run', 'typecheck')
Invoke-Gate 'frontend' 'frontend tests' 'npm' @('test')
if ($E2E) { Invoke-Gate 'frontend' 'browser E2E (API must be running)' 'npm' @('run', 'e2e') }

$results | Format-Table -AutoSize
if ($results.Result -contains 'FAIL') { exit 1 }
