# Rebuild the 05F load x temperature study end to end.
# Usage (from anywhere):  .\tools\run_05F.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$schem = Join-Path $root "schematics\05F_load_and_temperatures_steps"
$lt = Join-Path $env:LOCALAPPDATA "Programs\ADI\LTspice\LTspice.exe"

if (-not (Test-Path $lt)) { throw "LTspice not found at $lt" }
$env:PYTHONDONTWRITEBYTECODE = "1"

Push-Location $schem
try {
    Start-Process -FilePath $lt `
        -ArgumentList @("-netlist", "05F_load_and_temperatures_steps.asc") `
        -WorkingDirectory $schem -Wait
} finally {
    Pop-Location
}

python (Join-Path $root "tools\gen_05F_cases.py") --run --jobs 2
python (Join-Path $root "tools\analyze_05F.py")
python (Join-Path $root "tools\make_05F_plots.py")
