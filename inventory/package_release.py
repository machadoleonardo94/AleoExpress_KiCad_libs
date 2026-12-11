#!/usr/bin/env python3
"""Build the distributable zip for colleagues.

Layout inside the archive:
    AleoExpress-KiCad9-v9.0.0/
        symbols/ALeoExpress.kicad_sym
        footprints/Aleoexpress.pretty/
        Step files/
        README.md
        INSTALL.txt
        install.ps1      (Windows one-click)

Usage:  python inventory/package_release.py [version]
"""
import hashlib
import shutil
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
VERSION = sys.argv[1] if len(sys.argv) > 1 else "9.0.0"
NAME = f"AleoExpress-KiCad9-v{VERSION}"
OUT = REPO / "release"
STAGE = OUT / NAME

INSTALL = """AleoExpress KiCad 9 library - version {version}
============================================

Contents
  symbols\\ALeoExpress.kicad_sym        in-house symbols
  footprints\\Aleoexpress.pretty        in-house footprints
  Step files\\                         3D models

Requirement: KiCad 9.0.x. KiCad 10 also opens these files.

Automatic install (Windows)
  1. Extract this folder somewhere permanent.
  2. Right-click install.ps1 -> "Run with PowerShell".
  3. Restart KiCad.
The script copies the library to Documents\\KiCad\\9.0\\libraries\\AleoExpress,
points ALEOEXPRESS_3D at its Step files, and adds both libraries to your global
tables, backing those files up first.

Manual install
  1. Copy this folder to a permanent location.
  2. Preferences -> Configure Paths: add
         ALEOEXPRESS_3D = <folder>\\Step files
  3. Preferences -> Manage Symbol Libraries -> add
         (lib (name "ALeoExpress")(type "KiCad")(uri "<folder>/symbols/ALeoExpress.kicad_sym")(options "")(descr "AleoExpress symbols"))
  4. Preferences -> Manage Footprint Libraries -> add
         (lib (name "Aleoexpress")(type "KiCad")(uri "<folder>/footprints/Aleoexpress.pretty")(options "")(descr "AleoExpress footprints"))
  5. Restart KiCad.

Notes
  - Symbol library nickname is "ALeoExpress"; footprint nickname is "Aleoexpress".
  - Keep the files in KiCad 9 format if you send changes back.
""".format(version=VERSION)

INSTALL_PS1 = r"""$ErrorActionPreference = 'Stop'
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
"""


def main():
    if not (REPO / "symbols" / "ALeoExpress.kicad_sym").exists():
        sys.exit("symbols/ALeoExpress.kicad_sym not found")
    if STAGE.exists():
        shutil.rmtree(STAGE)
    STAGE.mkdir(parents=True)

    shutil.copytree(REPO / "symbols", STAGE / "symbols")
    shutil.copytree(REPO / "footprints", STAGE / "footprints")
    shutil.copytree(REPO / "Step files", STAGE / "Step files")
    (STAGE / "README.md").write_text((REPO / "README.md").read_text(encoding="utf-8"), encoding="utf-8")
    (STAGE / "INSTALL.txt").write_text(INSTALL, encoding="ascii")
    (STAGE / "install.ps1").write_text(INSTALL_PS1, encoding="utf-8-sig")

    archive = OUT / f"{NAME}.zip"
    if archive.exists():
        archive.unlink()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(STAGE.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(OUT))

    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    size = archive.stat().st_size / 1024 / 1024
    n_fp = len(list((STAGE / "footprints" / "Aleoexpress.pretty").glob("*.kicad_mod")))
    n_3d = len(list((STAGE / "Step files").iterdir()))
    print(f"built {archive.relative_to(REPO)}")
    print(f"  {size:.1f} MB, {n_fp} footprints, {n_3d} 3D files")
    print(f"  sha256 {digest}")


if __name__ == "__main__":
    main()
