<#
  One-step setup of the PostgreSQL + PostGIS version of the ADBMS project.

  What it does:
    1. Finds PostgreSQL (psql) and checks the login
    2. Creates database bu_e8_spatial (if missing) and checks that PostGIS is installed
    3. Runs postgis-version\schema.sql  -> tables, GiST indexes, 13 points, building polygon
    4. Runs postgis-version\queries.sql -> results\query_results_postgis.txt
    5. Runs build_map.py against PostgreSQL -> department_map_postgis.qgz / .pdf / .png

  Usage (or double-click setup_postgres.bat):
    .\setup_postgres.ps1                              # user postgres, password postgres, localhost:5432
    .\setup_postgres.ps1 -Password "mypassword"
    .\setup_postgres.ps1 -SkipMap
#>
param(
    [string]$PgHost = "localhost",
    [int]$Port = 5432,
    [string]$User = "postgres",
    [string]$Password = "postgres",
    [switch]$SkipMap
)
$ErrorActionPreference = "Continue"   # psql reports through exit codes; PowerShell 5.1 would treat its stderr as fatal
Set-Location -Path $PSScriptRoot
$env:PGOPTIONS = "-c client_min_messages=warning"   # hide harmless NOTICE lines
$DB = "bu_e8_spatial"

function Step($n, $text) { Write-Host ""; Write-Host "[$n/5] $text" -ForegroundColor Cyan }
function Ok($text)       { Write-Host "  OK  $text" -ForegroundColor Green }
function Warn($text)     { Write-Host "  !!  $text" -ForegroundColor Yellow }
function Fail($text)     { Write-Host "  XX  $text" -ForegroundColor Red; exit 1 }

# ---------------------------------------------------------------- 1. find psql
Step 1 "Finding PostgreSQL"
$psql = (Get-Command psql -ErrorAction SilentlyContinue).Source
if (-not $psql) {
    $psql = Get-ChildItem "C:\Program Files\PostgreSQL\*\bin\psql.exe" -ErrorAction SilentlyContinue |
            Sort-Object { [int]($_.Directory.Parent.Name -replace '\D', '') } -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $psql) {
    Warn "PostgreSQL was not found."
    Write-Host "      Install it from https://www.postgresql.org/download/windows/ (keep pgAdmin 4 ticked),"
    Write-Host "      or: winget install PostgreSQL.PostgreSQL.17"
    Write-Host "      Then add PostGIS: Stack Builder -> Spatial Extensions -> PostGIS."
    Fail "Install PostgreSQL + PostGIS, then run this again."
}
$env:PGPASSWORD = $Password
function Invoke-Psql([string[]]$a) { & $psql -h $PgHost -p $Port -U $User -v ON_ERROR_STOP=1 @a }

$ver = Invoke-Psql @("-d", "postgres", "-tAc", "SHOW server_version") 2>&1
if ($LASTEXITCODE -ne 0) { Warn ($ver | Out-String).Trim(); Fail "Could not log in as '$User' on ${PgHost}:$Port (check -Password)." }
Ok "Connected: PostgreSQL $(($ver | Select-Object -First 1).ToString().Trim())  ($psql)"

# ---------------------------------------------------------------- 2. database + PostGIS
Step 2 "Database $DB and PostGIS"
$exists = Invoke-Psql @("-d", "postgres", "-tAc", "SELECT 1 FROM pg_database WHERE datname = '$DB'")
if (-not $exists) { Invoke-Psql @("-d", "postgres", "-qc", "CREATE DATABASE $DB") | Out-Null; Ok "Created database $DB" }
else { Ok "Database $DB already exists" }
$avail = Invoke-Psql @("-d", $DB, "-tAc", "SELECT default_version FROM pg_available_extensions WHERE name = 'postgis'")
if (-not $avail) {
    Warn "PostGIS is not installed for this PostgreSQL server."
    Write-Host "      Open 'Application Stack Builder' (Start menu) -> your server -> Spatial Extensions -> PostGIS,"
    Write-Host "      or download the bundle from https://download.osgeo.org/postgis/windows/"
    Fail "Install PostGIS, then run this again."
}
Ok "PostGIS $avail available"

# ---------------------------------------------------------------- 3. schema
Step 3 "Creating tables (postgis-version\schema.sql)"
Invoke-Psql @("-d", $DB, "-q", "-f", "postgis-version\schema.sql") | Where-Object { $_ -match 'ready' } | ForEach-Object { Ok $_.Trim() }
if ($LASTEXITCODE -ne 0) { Fail "schema.sql failed (see the message above)." }

# ---------------------------------------------------------------- 4. queries
Step 4 "Running spatial queries (postgis-version\queries.sql)"
New-Item -ItemType Directory -Force "results" | Out-Null
Invoke-Psql @("-d", $DB, "-e", "-f", "postgis-version\queries.sql") | Out-File "results\query_results_postgis.txt" -Encoding utf8
if ($LASTEXITCODE -ne 0) { Fail "queries.sql failed." }
Ok "Output saved to results\query_results_postgis.txt"

# ---------------------------------------------------------------- 5. map
Step 5 "Building the QGIS map from PostgreSQL (build_map.py)"
if ($SkipMap) { Warn "Skipped (-SkipMap)."; exit 0 }
$qpy = Get-ChildItem "C:\Program Files\QGIS*\bin\python-qgis*.bat", "C:\OSGeo4W\bin\python-qgis*.bat" -ErrorAction SilentlyContinue |
       Sort-Object FullName -Descending | Select-Object -First 1
if (-not $qpy) { Warn "QGIS not found (install QGIS LTR from https://qgis.org). Database and queries are ready."; exit 0 }
$env:BU_BACKEND = "postgres"; $env:BU_PG_HOST = $PgHost; $env:BU_PG_PORT = "$Port"
$env:BU_PG_USER = $User; $env:BU_PG_PASSWORD = $Password
$ErrorActionPreference = "Continue"
cmd /c "`"$($qpy.FullName)`" build_map.py 2>&1" | Where-Object { $_ -notmatch 'PNG driver does not support update' } | ForEach-Object { "      $_" }
$ErrorActionPreference = "Stop"
if (-not (Test-Path "department_map_postgis.pdf")) { Fail "Map export failed (see messages above)." }
Ok "department_map_postgis.qgz, .pdf and .png created."

Write-Host ""
Write-Host "All done. Open department_map_postgis.qgz in QGIS, and postgis-version\queries.sql in pgAdmin 4 (database $DB)." -ForegroundColor Green
