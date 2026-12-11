$ErrorActionPreference = 'Stop'
Write-Host ''
Write-Host 'AleoExpress KiCad 9 library installer'
Write-Host '------------------------------------'

$src  = Split-Path -Parent $MyInvocation.MyCommand.Path
$base = Join-Path $env:USERPROFILE 'Documents\KiCad\9.0\libraries'
$dest = Join-Path $base 'AleoExpress'

New-Item -ItemType Directory -Force -Path $base | Out-Null
if (Test-Path $dest) { Remove-Item $dest -Recurse -Force }
New-Item -ItemType Directory -Force -Path $dest | Out-Null
Copy-Item (Join-Path $src '*') $dest -Recurse -Force
Write-Host "copied library to $dest"

$models = Join-Path $dest 'Step files'
[Environment]::SetEnvironmentVariable('ALEOEXPRESS_3D', $models, 'User')
Write-Host "ALEOEXPRESS_3D = $models"

$cfg = Join-Path $env:APPDATA 'kicad\9.0'
$symEntry = '(lib (name "ALeoExpress")(type "KiCad")(uri "' + ($dest -replace '\\','/') + '/symbols/ALeoExpress.kicad_sym")(options "")(descr "AleoExpress symbols"))'
$fpEntry  = '(lib (name "Aleoexpress")(type "KiCad")(uri "' + ($dest -replace '\\','/') + '/footprints/Aleoexpress.pretty")(options "")(descr "AleoExpress footprints"))'

function Add-Entry([string]$file, [string]$entry, [string]$marker) {
    if (-not (Test-Path $file)) {
        Write-Host "skip (not found): $file"
        return
    }
    $text = [IO.File]::ReadAllText($file)
    if ($text.Contains($marker)) {
        Write-Host "already registered: $file"
        return
    }
    Copy-Item $file "$file.bak" -Force
    $idx = $text.LastIndexOf(')')
    if ($idx -lt 0) { Write-Host "unexpected format: $file"; return }
    $new = $text.Substring(0, $idx) + "`t" + $entry + "`n" + $text.Substring($idx)
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText($file, $new, $utf8)
    Write-Host "registered in $file (backup: $file.bak)"
}

Add-Entry (Join-Path $cfg 'sym-lib-table') $symEntry 'ALeoExpress'
Add-Entry (Join-Path $cfg 'fp-lib-table')  $fpEntry  'Aleoexpress'

Write-Host ''
Write-Host 'Done. Restart KiCad, then the libraries appear as ALeoExpress and Aleoexpress.'
