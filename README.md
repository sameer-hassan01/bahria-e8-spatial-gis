# Spatial Database & GIS Map: Department Building, Bahria University E-8

ADBMS semester project. We surveyed the department building at Bahria University Islamabad (E-8 campus), stored its corners and entrances as spatial data (with their latitude/longitude) in **Microsoft SQL Server** and **PostgreSQL + PostGIS**, built the building footprint polygon in SQL, measured it with spatial queries, and mapped it live in **QGIS** over satellite imagery.

![Department map](department_map.png)

| Result | Value |
|---|---|
| Points stored | 13 (8 corners, 5 entrances) |
| Footprint area | **2,035.23 m²** |
| Perimeter | **183.36 m** |
| Main entrance → masjid corner | 47.05 m |
| Spatial indexes | 4 (geometry + geography on both tables) |

## Quick start

**You need:** Windows, [SQL Server 2022 Express](https://www.microsoft.com/en-us/sql-server/sql-server-downloads) with `sqlcmd`, and [QGIS LTR](https://qgis.org) for the map. SSMS is optional, for running queries by hand.

1. Download the repo: **Code → Download ZIP** and unzip it, or `git clone` it.
2. Double-click **`setup.bat`**.

That's it. The script:
1. checks it can log in to SQL Server with your Windows account
2. runs `schema.sql`, which creates the `bu_e8_spatial` database, tables, constraints, spatial indexes, the 13 points and the building polygon
3. runs `queries.sql` and saves the output to `results/query_results.txt`
4. finds QGIS and runs `build_map.py`, which creates `department_map.qgz`, `.pdf` and `.png`

**Options** (from PowerShell in the project folder):

```powershell
.\setup.ps1                          # default: server .\SQLEXPRESS
.\setup.ps1 -Server localhost        # if SQL Server was installed as the default instance
.\setup.ps1 -Server ".\NAME"         # any other named instance
.\setup.ps1 -InstallQgis             # also install QGIS LTR with winget if it's missing
.\setup.ps1 -SkipMap                 # database + queries only
```

Not sure what your server is called? Run `Get-Service MSSQL*` in PowerShell:
- `MSSQL$SQLEXPRESS` means `.\SQLEXPRESS`
- `MSSQLSERVER` means `localhost`

### PostgreSQL + PostGIS version

**You need:** [PostgreSQL 15+](https://www.postgresql.org/download/windows/) with pgAdmin 4, plus PostGIS. To add PostGIS, use Stack Builder → Spatial Extensions, or the [OSGeo bundle](https://download.osgeo.org/postgis/windows/).

Double-click **`setup_postgres.bat`**. It logs in as `postgres` / `postgres` by default; if your password differs, run `.\setup_postgres.ps1 -Password yourpassword`. The script:
1. creates `bu_e8_spatial`
2. runs `postgis-version/schema.sql` and `postgis-version/queries.sql`
3. writes the output to `results/query_results_postgis.txt`
4. builds `department_map_postgis.qgz`, `.pdf` and `.png` from PostgreSQL

## Running it by hand

- **SSMS:** connect to `.\SQLEXPRESS` with Windows Authentication. If you get *"The certificate chain was issued by an authority that is not trusted"*, click **Options >>**, tick **Trust server certificate** and connect. Open `schema.sql` and press F5, then do the same with `queries.sql`.
- **QGIS:** open `department_map.qgz`. It reads the layers live from SQL Server. Print layout: **Project → Layouts → Department Map**.

## Files

| File | What it is |
|---|---|
| `coordinates.csv` | Field dataset: 13 points (C01–C08 corners, E01–E05 entrances) |
| `schema.sql` | Database, tables, constraints, spatial indexes, data, polygon |
| `queries.sql` | 11 spatial queries (4 required + 7 extra) |
| `results/query_results.txt` | Output of every query |
| `department_map.qgz` | QGIS project (Google Satellite basemap + SQL Server layers + print layout) |
| `department_map.pdf` / `.png` | Exported map: title, legend, north arrow, scale bar |
| `screenshots/` | SSMS screenshots of each query with its results |
| `VIVA_PREP.docx` | **Viva guide:** how the project was built, key concepts, 26 likely questions with answers |
| `setup.ps1` / `setup.bat` | One-step setup |
| `build_map.py` | PyQGIS script that builds the QGIS project and exports the map |
| `make_viva_doc.py` | Regenerates `VIVA_PREP.docx` |
| `point-picker.html` | Tool used to collect coordinates on satellite imagery (open in a browser) |
| `postgis-version/` | The same schema and queries for PostgreSQL + PostGIS |
| `setup_postgres.ps1` / `setup_postgres.bat` | One-step setup of the PostgreSQL version |
| `department_map_postgis.*` | The same map, read live from PostgreSQL |
| `screenshots/pgadmin/` | pgAdmin 4 screenshots of the PostGIS queries |

## How it works (short version)

- **Data capture:** GPS on campus was unreliable (signal interference, multipath off concrete walls), so the points were placed on satellite imagery with `point-picker.html`. Corners go clockwise, C01→C08.
- **Two spatial columns per table:**
  - `geom` (GEOMETRY) is flat and measured in degrees. QGIS uses it for drawing.
  - `geog` (GEOGRAPHY) models the round Earth and measures in metres. All distances and areas use it.
- **Polygon:** `STRING_AGG … WITHIN GROUP (ORDER BY point_id)` joins the corners into WKT, and the ring is closed by repeating the first corner. Geography uses the left-hand rule, so the clockwise ring is flipped with `ReorientObject()`.
- **Spatial indexes:** `GEOMETRY_AUTO_GRID` (with a bounding box around E-8) and `GEOGRAPHY_AUTO_GRID`.

The full explanation is in **`VIVA_PREP.docx`**.
