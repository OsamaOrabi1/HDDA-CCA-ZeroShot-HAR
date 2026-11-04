param(
    [ValidateSet('check','h1','transfer','null','lopo','ceiling','report','all','benchmark')]
    [string]$Stage = 'check',
    [int]$Start = 0,
    [int]$Stop = 1000,
    [string]$Output = 'results/full',
    [int]$Threads = 1
)
$ErrorActionPreference = 'Stop'
$ProjectRoot = Split-Path -Parent $PSScriptRoot
$PythonPath = Join-Path $ProjectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $PythonPath)) { $PythonPath = 'python' }
if ($Stage -eq 'benchmark' -and $Output -eq 'results/full') { $Output = 'results/benchmark' }
Push-Location -LiteralPath $ProjectRoot
try {
    & $PythonPath scripts/run_study.py $Stage --start $Start --stop $Stop --output $Output --threads $Threads
    if ($LASTEXITCODE -ne 0) { throw "Study exited with code $LASTEXITCODE" }
} finally { Pop-Location }
