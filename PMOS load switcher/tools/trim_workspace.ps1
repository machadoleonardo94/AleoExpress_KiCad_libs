# One-off publishing trim for the PMOS load switcher study.
#
# Keeps the human-readable evidence (schematics, READMEs, result plots, CSVs,
# JSON, models, tools), archives the generated LTspice decks into small ZIPs,
# and removes the regenerable binary data. Safe to re-run: archives are
# rebuilt and already-removed sources are skipped.
#
# Run from the study folder:
#   pwsh -File tools/trim_workspace.ps1
$ErrorActionPreference = 'Stop'

$root = Split-Path -Parent $PSScriptRoot
if (-not (Test-Path (Join-Path $root 'COMBINED_REPORT_NOTES.md'))) {
    throw "Refusing: $root does not look like the study folder."
}
Set-Location $root

function Remove-Target([string]$Path) {
    if (Test-Path -LiteralPath $Path) {
        Remove-Item -LiteralPath $Path -Recurse -Force
        Write-Host "removed $Path"
    }
}

# 1. Regenerable binary data -------------------------------------------------
$binary = Get-ChildItem -Recurse -File -Include *.raw, *.db, *.pyc
$bytes = ($binary | Measure-Object Length -Sum).Sum
foreach ($f in $binary) { Remove-Item -LiteralPath $f.FullName -Force }
Write-Host ("deleted {0} raw/db/pyc files ({1:N1} MB)" -f $binary.Count, ($bytes / 1MB))

# 2. Archive the generated case decks ---------------------------------------
$archive = Join-Path $root 'archive'
New-Item -ItemType Directory -Force -Path $archive | Out-Null
Add-Type -AssemblyName System.IO.Compression.FileSystem

$decks = @(
    @{ Name = 'cases_report.zip';  Source = 'report\cases';                                                        Expected = 454 },
    @{ Name = 'cases_05C_sim.zip'; Source = 'schematics\05C_load_switcher_drain_source_compare\sim\cases';         Expected = 92 },
    @{ Name = 'cases_05D_sim.zip'; Source = 'schematics\05D_overheating_performance_degradation\sim\cases';         Expected = 144 },
    @{ Name = 'cases_07_sim.zip';  Source = 'schematics\07_15V_switcher\sim\cases';                                Expected = 46 },
    @{ Name = 'cases_05F_sim.zip'; Source = 'schematics\05F_load_and_temperatures_steps\cases';                    Expected = 624 }
)
foreach ($deck in $decks) {
    $src = Join-Path $root $deck.Source
    if (-not (Test-Path -LiteralPath $src)) { Write-Host "skip missing $($deck.Source)"; continue }
    $dest = Join-Path $archive $deck.Name
    if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
    Compress-Archive -Path (Join-Path $src '*') -DestinationPath $dest -CompressionLevel Optimal
    $zip = [System.IO.Compression.ZipFile]::OpenRead($dest)
    $entries = $zip.Entries.Count
    $zip.Dispose()
    if ($entries -lt 1) { throw "empty archive $($deck.Name)" }
    $have = (Get-ChildItem -LiteralPath $src -File).Count
    Write-Host ("archived {0}: {1} entries ({2} source files, expected {3})" -f $deck.Name, $entries, $have, $deck.Expected)
}

$logDir = 'schematics\07_15V_switcher\results'
$logSrc = Join-Path $root $logDir
$logDest = Join-Path $archive 'logs_07_15V.zip'
if (Test-Path -LiteralPath $logDest) { Remove-Item -LiteralPath $logDest -Force }
Compress-Archive -Path (Join-Path $logSrc '*_cir.log') -DestinationPath $logDest -CompressionLevel Optimal
$zip = [System.IO.Compression.ZipFile]::OpenRead($logDest)
Write-Host ("archived logs_07_15V.zip: {0} entries" -f $zip.Entries.Count)
$zip.Dispose()

# 3. Only now remove the archived sources -----------------------------------
foreach ($deck in $decks) { Remove-Target (Join-Path $root $deck.Source) }
Get-ChildItem -LiteralPath $logSrc -File -Filter '*_cir.log' | Remove-Item -Force
Write-Host "removed 07 per-case logs (15v_switcher_asc.log kept)"

# 4. Scratch, caches and proof renders --------------------------------------
foreach ($d in @('tmp_compare_05', 'tmp_compare_05B', '_acl_recovery',
                 'tools\__pycache__', 'showcase\_preview')) {
    Remove-Target (Join-Path $root $d)
}
foreach ($f in @('report\_p2.png', 'report\_p13.png', 'tools\_probe.py', 'tools\_fix.py')) {
    Remove-Target (Join-Path $root $f)
}

# 5. Report ------------------------------------------------------------------
$files = Get-ChildItem -Recurse -File
$size = ($files | Measure-Object Length -Sum).Sum
Write-Host ("TRIM COMPLETE: {0} files, {1:N1} MB" -f $files.Count, ($size / 1MB))
