# Implementation Plan: Groundwater Level Map for Punjab and Haryana

How to build the click-to-explore map described in the PRD, from the delivered model files to a deployed site. Draft v1, 28 November 2026. This plan does not build the site, it only specifies how.

## 1. Approach in one page

The PINN has already been run, and its output sits in a 1 km monthly grid. So the website is a lookup-and-display tool, not an inference engine:

1. A one-off Python script converts the NetCDF into a compact, fast store and rasterizes the zone and mask layers onto the same grid.
2. A small FastAPI service answers one question: which grid cells lie inside this circle, for this month?
3. A static front-end (Leaflet on OpenStreetMap) takes the click, calls the API, interpolates the returned cells into a smooth image, and draws it clipped to the circle.

Decision (confirmed): a server is recommended because the grid cube is large (773 MB uncompressed). A server-free version is possible, by splitting the data into one small binary file per month and doing everything in the browser, but it needs more preprocessing and downloads more data per click. Everything below assumes the FastAPI route.

## 2. Tech stack (all free and open source)

| Layer | Tool | Why |
| --- | --- | --- |
| Map | Leaflet, OpenStreetMap tiles | Light, no API key |
| Coordinates in browser | proj4js | Converts web map coordinates to UTM 43N for interpolation |
| Point-in-polygon in browser | Turf.js | Instant check that a click is inside the study area |
| Chart | Chart.js or uPlot | Small time-series chart |
| API | FastAPI with Uvicorn | Simple, fast, typed |
| Data access | xarray, Zarr, numpy | Lazy chunked reads of the cube |
| Geo tools | pyproj, rasterio, geopandas | Projection and rasterizing |
| Tests | pytest, Playwright | API checks and click-through checks |

## 3. Repository layout

- data\_raw: the files you uploaded, untouched
- data\_build: output of the prepare step (Zarr store, mask rasters, copied GeoJSON)
- scripts/prepare\_data.py: the one-off converter
- api: FastAPI app, loaders, circle-selection code, tests
- web: index.html, css (theme tokens), js (map, state, renderer, panel, chart), static layers
- docs: the PRD and this plan

## 4. Phases

The estimates assume one developer working part-time. Each phase has an exit check, so a failure shows up early.

### Phase 0: Setup (0.5 day)

Create the repo and virtual environment, install the tools above, and copy the uploaded files into data\_raw.

Exit check: the NetCDF opens and prints its four variables and 276 time steps.

### Phase 1: Data preparation (1 to 2 days)

Write scripts/prepare\_data.py to do the following:

- Load the NetCDF and confirm the grid: 271 by 323 cells, 1,000 m spacing, EPSG:32643. Note that the y coordinates ascend, so row 0 is the southern edge, and cell centres sit 500 m inside the bounds (484,500 east, 3,184,500 north for the first cell).
- Cast the four variables to float32 and write a Zarr store, chunked about 12 months by 64 by 64 cells. That chunk shape serves both a single-month circle read and a single-cell time series well.
- Rasterize three layers onto the same grid, taking care to match the ascending y order: the zone number per cell (from zones.geojson), a study-area flag, and a not-shown flag.
- Save a small grid.json holding the origin, cell size, shape and the month list with its estimate or forecast flag.
- Copy the GeoJSON layers and metadata.json into the web folder.

Exit check: reading any cell from the Zarr store returns exactly the NetCDF value, and the cell counts match metadata.json (35,636 in the study area, 34,574 with values).

### Phase 2: API (1 to 2 days)

Three endpoints, all read-only:

- Metadata: returns the model version, accuracy figures, disclaimers and month list from metadata.json.
- Circle: takes latitude, longitude, radius in km (1 to 20) and month. It returns the cells inside the circle plus a margin ring, each with easting, northing, depth, 90% range, spread and zone, together with summary numbers (mean, minimum, maximum, mean range, cells inside, share of the circle with no data) and the estimate or forecast flag.
- Series: takes latitude and longitude and returns depth and range for every month at the clicked cell (and optionally the circle mean).

Circle selection works like this:

1. Convert the click from longitude and latitude to UTM metres with pyproj (always\_xy).
2. Take the bounding box of the circle plus 1.5 km, and compute each candidate cell's distance from the click.
3. Cells within the radius are the inside set. Cells between the radius and radius plus 1.5 km are the margin set. The margin is needed because bilinear interpolation at a pixel on the circle edge uses its four surrounding cell centres, which can lie up to 1.41 km further out.
4. Drop cells that are masked or empty, and report how many were dropped.

Validation: reject radius outside 1 to 20, months outside 2005-01 to 2027-12, and clicks outside the study-area raster with clear error messages. Set long cache headers, since the data never changes.

Exit check: automated tests compare the API output against direct NetCDF reads for at least 100 random circles.

### Phase 3: Map, click and circle (2 days)

- Initialise Leaflet on the study-area bounds, with panning limited to the region plus a margin, and add the OSM tile layer with its attribution.
- Load study\_area.geojson and draw the outline. Check each click against it with Turf.js, so clicks outside never reach the server.
- On a valid click, place the orange marker, draw the circle with L.circle (the radius is in metres), and call the API with an AbortController so a newer request cancels an older one.
- Keep the state (click point, radius, month, raw or smooth) in one small store, and write it to the URL hash for shareable links.

Exit check: clicking moves the circle, and out-of-area clicks show the message.

### Phase 4: Heatmap renderer (2 days)

This is the core of the product. Build it as one module that takes the API cells and returns an image overlay:

1. Choose the circle's bounding square in web-map (Web Mercator) coordinates and make a canvas of about 256 by 256 pixels.
2. For each pixel inside the circle, convert its position back to latitude and longitude, then to UTM using proj4js, then to a fractional grid position.
3. Interpolate bilinearly from the four surrounding cells. If a neighbour has no value, renormalise the weights over the valid neighbours, and leave the pixel transparent if less than half the weight is valid.
4. Map the depth through a 256-step colour table built from the blue ramp: light blue for deep water, dark blue for shallow water, on the fixed 0 to 55 m scale.
5. Add the canvas to the map with L.imageOverlay, using the corner latitudes and longitudes of the square, at about 75% opacity. Leaflet stretches it linearly in Web Mercator, which matches how the canvas was built.
6. The raw-cells mode skips step 3 and fills each pixel with its nearest cell value instead.

Exit check: render the Nov 2005, Nov 2018 and Nov 2027 months and compare them with preview.png. Shallow areas must be dark blue, and the south-east and the deep central zone must look the same.

### Phase 5: Interface and theme (2 days)

- Build the side panel: radius slider (showing radius, diameter and the live cell count), month slider and dropdown, estimate or forecast badge, results cards, accuracy line, legend, and an About button that opens the six disclaimers.
- Build the time-series chart with the forecast period shaded and the 90% range as a band.
- Apply the theme from section 6, then add the layer toggles (districts, zones, wells) and the empty, loading and error states.
- Make it responsive: the panel becomes a bottom sheet under about 768 px.

Exit check: every PRD requirement from FR-1 to FR-16 can be demonstrated by hand.

### Phase 6: Testing and quality (1 to 2 days)

- API tests: coordinate round trip, expected cell counts at 1, 2, 5, 10 and 20 km, masked and edge handling, and month validation.
- Renderer tests: a flat input must give a flat colour, and a known gradient must give a monotonic colour change.
- End-to-end tests (Playwright): click, change radius, change month, click outside the area, click on the foothills.
- Manual checks: keyboard use of both sliders, a 360 px wide screen, Chrome, Firefox and Safari, and the contrast of orange controls on off-white.

### Phase 7: Deployment (1 day)

- Host the static front-end on any free static host, and the API on any small always-on or scale-to-zero host. Free-tier limits change often, so check them before choosing. A 20 km circle response is only a few tens of kilobytes, so bandwidth is not a concern.
- Open-access OSM tiles are not intended for heavy public traffic. For a public launch, use a free tile provider whose terms allow it, or self-host tiles. Keep the OSM attribution either way.
- Enable CORS for the front-end's origin, gzip responses, and show the model version (forecast-v1) in the footer.

## 5. Timeline

| Phase | Effort |
| --- | --- |
| 0 Setup | 0.5 day |
| 1 Data preparation | 1 to 2 days |
| 2 API | 1 to 2 days |
| 3 Map, click, circle | 2 days |
| 4 Heatmap renderer | 2 days |
| 5 Interface and theme | 2 days |
| 6 Testing | 1 to 2 days |
| 7 Deployment | 1 day |
| Total | About 10 to 13 working days |

## 6. Theme tokens

The palette from the PRD, as CSS variables that the whole interface reads from, so the look can be changed in one place:

```css
:root {
  --bg: #F5F2EC;
  --main: #2F3237;
  --text-2: #5C6068;
  --line: #DAD5CA;
  --accent: #A85A25;
  --accent-hover: #8F4B1D;
  --accent-soft: #EAD9C9;
  --on-accent: #F5F2EC;
  --water-deep: #E3EEF8;
  --water-mid: #3A78B8;
  --water-shallow: #08306B;
}
```

Rules of use: the dark grey carries the header and text, off-white carries the background and panels, and orange is only for things the user can press, drag or has selected (buttons, slider handles, the circle outline, the marker). The blue is reserved for the heatmap and its legend, so the data always stands out.

## 7. Key risks and how the plan handles them

- Misreading smoothness as detail: the raw-cells mode, the cell count beside the slider, and a note under the map.
- Over-trust in values: the accuracy line, the plus-or-minus range, and the estimate or forecast badge sit next to every number.
- Projection mistakes: the y-axis order and the half-cell offset are the most likely bugs, which is why Phase 1 and Phase 4 each have a hard comparison check against the original data and preview.png.
- Slow rendering at 20 km: the canvas is fixed at about 256 by 256 pixels whatever the radius, so cost does not grow with the circle.

## 8. Decisions

1. Decided: FastAPI server.
2. Decided: no S, T or pumping values are exported from the model, so the results panel shows the zone number only.
3. Decided: run on localhost for now. Pick a hosting provider later, which will also settle the tile source.
4. Decided: use OpenStreetMap standard tiles locally. Before a public launch, switch to self-hosted tiles or a provider whose free terms allow the traffic, which only needs a change of tile URL in Leaflet.
5. Still open: whether a 20 km maximum radius and a current-month default are right. They stay as written until someone objects.
