# Voiceover script: ADBMS spatial database & GIS map video

**Length:** about 6 minutes, 12 scenes. Each scene matches a section of the footage.
**Pace:** calm and clear, about 140 words a minute. The times next to each scene are targets, not strict.

## How to record

1. Find a quiet room. A phone voice-memo app is fine; hold the phone about 20 cm from your mouth.
2. Play `video/ROUGH_CUT.mp4` on your laptop and read along, so your words land on the right footage. (Optional, but it helps the timing.)
3. Record it **all in one take**, and **pause for about 2 seconds between scenes**. Don't read the scene headings aloud.
4. Made a mistake? Pause, then repeat the whole sentence. I'll cut the bad take.
5. Splitting it between group members is fine: each person records their scenes as separate files named `S01.m4a`, `S02.m4a` and so on.
6. Send me the audio file (m4a, mp3 or wav are all fine). I'll cut the final video to your voice.

---

### Scene 1: Title (0:00, about 12 s)
*On screen: title card*

> Hello everyone. This is our ADBMS semester project: a spatial database and GIS map of our department building at Bahria University Islamabad, E-8 campus.

### Scene 2: The problem (0:12, about 23 s)
*On screen: "The problem" card*

> Here's the problem we started with. OpenStreetMap shows the outer boundary of the E-8 campus, but none of the buildings inside it. So our goal was to model our department building as real spatial data. That meant four steps: capture real coordinates, store them as spatial objects in an advanced database, analyse them with spatial SQL, and visualise the result live in a GIS.

### Scene 3: How it fits together (0:35, about 20 s)
*On screen: system diagram*

> This is how the system fits together. We captured thirteen points on satellite imagery. We stored them in SQL Server, and in PostgreSQL with PostGIS. We analysed them with eleven spatial queries. And QGIS reads the tables directly from the database, so the map always shows the current data.

### Scene 4: Data collection (0:55, about 35 s)
*On screen: points being placed on the satellite image*

> Step one: data collection. The project guide asks us to drop GPS pins at each corner, but GPS on campus was unreliable. There's signal interference, and the concrete walls bounce the satellite signal, so the location drifts by five to fifteen metres. So, as the guide itself recommends, we placed each point directly on the satellite image. We clicked the eight corners in clockwise order, C-zero-one to C-zero-eight, then the five entrances, E-zero-one to E-zero-five. The tool shows the perimeter and area as we go, and exports the points as SQL insert statements.

### Scene 5: Database design (1:30, about 35 s)
*On screen: SSMS showing the table structure, then all 13 points*

> Step two: the database. In SQL Server we created a database called B-U E-8 spatial, with two tables. Department points stores each point's code, label and type, its raw latitude and longitude, and two spatial columns. Geometry is a flat model, used for drawing. Geography is a round-Earth model that measures in metres. Constraints protect the data: a primary key, unique codes, a check on the point type, and a check that everything uses SRID forty-three twenty-six, the WGS eighty-four GPS coordinate system.

### Scene 6: Spatial SQL (2:05, about 55 s)
*On screen: SSMS running Queries 2, 3, 4, 11 and 10*

> Step three: spatial SQL. Here, the database calculates the real distance from the main entrance to the masjid corner: forty-seven point zero five metres.
>
> Next, the building itself. The polygon was built automatically in SQL, by joining the eight corners in order and closing the ring. Its perimeter is one hundred and eighty-three point three six metres, and its footprint is about two thousand and thirty-five square metres.
>
> This query checks which points lie within two metres of the building. All the corners and two of the entrances do. The café, corridor and sick-bay entrances fall outside, because they sit on porches or separate structures next to the main block.
>
> The polygon table also stores the building's own coordinates: its centre point, and every corner as text. And finally, these are the four spatial indexes that make these searches fast.

### Scene 7: Key concepts (3:00, about 25 s)
*On screen: concepts card*

> Three ideas make this work. Geometry treats the world as flat, so we use it for drawing. Geography models the curved Earth, so every distance and area comes out in real metres. And spatial indexes: SQL Server divides space into a grid of cells, and PostGIS uses a GiST tree of bounding boxes. Both quickly filter the candidates, then run the exact calculation.

### Scene 8: PostgreSQL + PostGIS (3:25, about 45 s)
*On screen: pgAdmin 4: tables, CREATE TABLE, then queries*

> The project brief specifies PostgreSQL with PostGIS, so we built the same database there as well. This is pgAdmin 4, with our two tables. Here's the building polygon table: its shape is stored in a PostGIS geometry column of type Polygon, in SRID forty-three twenty-six, next to its centre coordinates. PostGIS is installed, and the same queries give exactly the same answers: one hundred and eighty-three point three six metres, and about two thousand and thirty-five square metres. The same two-metre check, a nearest-neighbour search that uses the GiST index, and the building's coordinates.

### Scene 9: Live map in QGIS (4:10, about 55 s)
*On screen: QGIS: zoom out and in, layers switched off and on, Identify tool*

> Step four: the live map in QGIS. These layers are read straight from the database, on top of Google satellite imagery. Zooming out shows where the building sits in E-8, and back in.
>
> Turning off the satellite image shows the pure data: the building polygon and the thirteen points. The building footprint is its own layer, and so are the surveyed points.
>
> With the Identify tool, clicking the building shows its database record: eight corners, and its centre at thirty-three point seven one five six north, seventy-three point zero two eight nine east. Clicking the main entrance shows its row, with its exact latitude and longitude. Because it's a live connection, if we change a value in the database, the map shows it after a refresh.

### Scene 10: Final map layout (5:05, about 25 s)
*On screen: the exported A4 map, slowly zooming and panning*

> Finally, the print layout. The map is framed by a latitude and longitude grid, with a north arrow and a scale bar. On the right are a locator showing the building on campus, the area and perimeter read straight from the database, the legend, and a table of every point with its coordinates.

### Scene 11: Results (5:30, about 20 s)
*On screen: results card*

> To sum up: a footprint of two thousand and thirty-five point two three square metres, a perimeter of one hundred and eighty-three point three six metres, thirteen surveyed points, and identical answers from SQL Server and from PostgreSQL.

### Scene 12: Closing (5:50, about 10 s)
*On screen: thank-you card with the GitHub link*

> All our scripts, queries and setup files are on our GitHub repository. Thank you for watching.
