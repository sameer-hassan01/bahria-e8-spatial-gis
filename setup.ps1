<#
  One-step setup for the ADBMS spatial project (Bahria University E-8 department building).

  What it does:
    1. Checks that SQL Server and sqlcmd are installed and that it can log in (Windows authentication)
    2. Runs schema.sql   -> creates database bu_e8_spatial, tables, spatial indexes, data, polygon
    3. Runs queries.sql  -> saves all query output to results\query_results.txt
    4. Finds QGIS (optionally installs it) and runs build_map.py
                         -> department_map.qgz / .pdf / .png

  Usage (from this folder, or just double-click setup.bat):
    .\setup.ps1                                  # uses .\SQLEXPRESS
    .\setup.ps1 -Server localhost                # default (unnamed) SQL Server instance
    .\setup.ps1 -Server ".\MYINSTANCE"           # a named instance
    .\setup.ps1 -InstallQgis                     # also install QGIS LTR with winget if it is missing
    .\setup.ps1 -SkipMap                         # database + queries only
#>
param(
    [string]$Server = ".\SQLEXPRESS",
    [switch]$InstallQgis,
    [switch]$SkipMap
)
$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

function Step($n, $text) { Write-Host ""; Write-Host "[$n/4] $text" -ForegroundColor Cyan }
function Ok($text)       { Write-Host "  OK  $text" -ForegroundColor Green }
function Warn($text)     { Write-Host "  !!  $text" -ForegroundColor Yellow }
function Fail($text)     { Write-Host "  XX  $text" -ForegroundColor Red; exit 1 }

# ---------------------------------------------------------------- 1. SQL Server
Step 1 "Checking SQL Server ($Server)"
if (-not (Get-Command sqlcmd -ErrorAction SilentlyContinue)) {
    Warn "sqlcmd was not found."
    Write-Host "      Install SQL Server 2022 Express (with its command-line tools) from:"
    Write-Host "      https://www.microsoft.com/en-us/sql-server/sql-server-downloads"
    Write-Host "      or:  winget install Microsoft.SQLServer.2022.Express ; winget install Microsoft.Sqlcmd"
    Fail "Install SQL Server + sqlcmd, then run setup again."
}
$services = Get-Service | Where-Object { $_.Name -like 'MSSQL*' -and $_.Name -notlike 'MSSQLFDLauncher*' }
if ($services) { Write-Host ("      SQL Server services on this PC: " + (($services | ForEach-Object { "$($_.Name) ($($_.Status))" }) -join ", ")) }

# -C = trust the server's self-signed certificate, -E = Windows login, -b = stop on error
$probe = & sqlcmd -S $Server -E -C -b -h -1 -W -Q "SET NOCOUNT ON; SELECT CAST(SERVERPROPERTY('ProductVersion') AS varchar(20));" 2>&1
if ($LASTEXITCODE -ne 0) {
    Warn ($probe | Out-String).Trim()
    Write-Host "      Tips: MSSQL`$SQLEXPRESS -> use -Server .\SQLEXPRESS ; MSSQLSERVER -> use -Server localhost ;"
    Write-Host "            MSSQL`$NAME -> use -Server .\NAME . Make sure the service is Running."
    Fail "Could not log in to $Server."
}
Ok "Connected to SQL Server version $(($probe | Select-Object -First 1).ToString().Trim())"

# ---------------------------------------------------------------- 2. schema
Step 2 "Creating database bu_e8_spatial (schema.sql)"
& sqlcmd -S $Server -E -C -b -I -i "schema.sql"
if ($LASTEXITCODE -ne 0) { Fail "schema.sql failed (see the message above)." }
Ok "Tables, spatial indexes, 13 points and the building polygon created."

# ---------------------------------------------------------------- 3. queries
Step 3 "Running spatial queries (queries.sql)"
New-Item -ItemType Directory -Force "results" | Out-Null
& sqlcmd -S $Server -E -C -b -I -W -i "queries.sql" -o "results\query_results.txt"
if ($LASTEXITCODE -ne 0) { Fail "queries.sql failed: open results\query_results.txt for details." }
$area = Select-String -Path "results\query_results.txt" -Pattern "Department Building - Bahria University E-8\s+([\d.]+)\s+([\d.]+)" | Select-Object -First 1
if ($area) { Ok ("Perimeter {0} m, footprint area {1} m2  (all output in results\query_results.txt)" -f $area.Matches[0].Groups[1].Value, $area.Matches[0].Groups[2].Value) }
else { Ok "Output saved to results\query_results.txt" }

# ---------------------------------------------------------------- 4. QGIS map
Step 4 "Building the QGIS map (build_map.py)"
if ($SkipMap) { Warn "Skipped (-SkipMap)."; exit 0 }

function Find-QgisPython {
    Get-ChildItem "C:\Program Files\QGIS*\bin\python-qgis*.bat", "C:\OSGeo4W\bin\python-qgis*.bat" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
}
$qpy = Find-QgisPython
if (-not $qpy -and $InstallQgis) {
    Write-Host "      Installing QGIS LTR with winget (about 1.5 GB, Windows may ask for admin approval)..."
    winget install --id OSGeo.QGIS_LTR -e --silent --accept-package-agreements --accept-source-agreements
    $qpy = Find-QgisPython
}
if (-not $qpy) {
    Warn "QGIS was not found. Install QGIS LTR from https://qgis.org (or run: .\setup.ps1 -InstallQgis)."
    Warn "The database and queries are ready; only the map step was skipped."
    exit 0
}
Write-Host "      Using $($qpy.FullName)"
$env:BU_SQL_SERVER = ($Server -replace '^\.\\', 'localhost\') -replace '^\.$', 'localhost'
# run through cmd so QGIS's harmless stderr warnings stay plain text (PowerShell 5.1 would treat them as errors)
$ErrorActionPreference = "Continue"
cmd /c "`"$($qpy.FullName)`" build_map.py 2>&1" | Where-Object { $_ -notmatch 'PNG driver does not support update' } | ForEach-Object { "      $_" }
$ErrorActionPreference = "Stop"
if (-not (Test-Path "department_map.pdf")) { Fail "Map export failed (see messages above)." }
Ok "department_map.qgz, department_map.pdf and department_map.png created."

Write-Host ""
Write-Host "All done. Next: open department_map.qgz in QGIS, and queries.sql in SSMS (server $Server)." -ForegroundColor Green
Write-Host "Viva preparation: VIVA_PREP.docx"
