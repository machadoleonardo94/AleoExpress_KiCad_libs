# Rebuild the 05D study end to end.
# Usage (from anywhere):  .\tools\run_05D.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$schem = Join-Path $root "schematics\05D_overheating_performance_degradation"
$lt = Join-Path $env:LOCALAPPDATA "Programs\ADI\LTspice\LTspice.exe"

if (-not (Test-Path $lt)) { throw "LTspice not found at $lt" }

Push-Location $schem
try {
    & $lt -netlist "05D_overheating_performance_degradation.asc"
} finally {
    Pop-Location
}

python (Join-Path $root "tools\gen_05D_cases.py") --run
python (Join-Path $root "tools\analyze_05D.py")
python (Join-Path $root "tools\make_05D_plots.py")
python (Join-Path $root "tools\build_05D_report.py")
