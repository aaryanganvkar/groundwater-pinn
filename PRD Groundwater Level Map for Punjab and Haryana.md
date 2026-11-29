# PRD: Groundwater Level Map for Punjab and Haryana

Product requirements for a click-to-explore web map built on the trained zoned PINN outputs (model version forecast-v1). Draft v1, 28 November 2026.

## 1. Summary

A free, open-source website where a user clicks anywhere inside the 16-district Punjab and Haryana study area, chooses a circle radius with a slider (default 5 km), and sees a blue heatmap of modelled groundwater level inside that circle for any month from January 2005 to December 2027. Darker blue means shallower depth to water, which is a higher water table.

The site reads precomputed model output. It does not run the neural network live, and nothing on it is measured data.

## 2. Problem and goals

The model's results currently exist only as a 773 MB-uncompressed NetCDF cube and GeoJSON files. Nobody can look at them without GIS or Python skills.

Goals:

1. Let anyone inspect modelled groundwater at any point in the study area with a single click.
2. Show every value honestly: with its uncertainty range, and labelled as a model estimate or a forecast.
3. Use only free, open-source software and open data.

Non-goals for v1:

- Running the PINN live, or anything finer than the 1 km model grid.
- Showing storativity (S), transmissivity (T) or pumping values. These are not in the delivered files, only the zone polygons are.
- Measured or real-time readings, or any area outside the study area.
- User accounts, a native mobile app, or policy advice.

## 3. Users

- Evaluators and researchers who want to see what the model produced and how reliable it is.
- Water-resource planners who want an indicative picture of an area, understanding it is a model estimate.
- Students and the interested public.

The interface must make sense without any hydrology background.

## 4. Fixed data inputs

| File | Content | Used for |
| --- | --- | --- |
| water\_level\_monthly.nc | 4 variables on a 271 x 323 grid, 276 months | Heatmap values, uncertainty, time series |
| metadata.json | Dates, accuracy, disclaimers, grid definition | Labels, notices, estimate vs forecast flag |
| study\_area.geojson | Outline of the 16-district area | Click validation, outline layer |
| not\_shown.geojson | Foothills and water-above-ground cells | Masked-cell messages |
| zones.geojson | 4 zone polygons | Zone number in results, optional layer |
| districts.geojson | 16 district polygons | Optional layer |
| wells.geojson | About 1,000 wells | Optional layer |
| preview.png | Maps for Nov 2005, 2018, 2027 | Visual check of the finished heatmap |

Key facts that shape the product:

- Grid: 1 km cells, projection EPSG:32643 (UTM zone 43N). 35,636 cells lie in the study area, 34,574 of them have values.
- Time: monthly, 2005-01 to 2027-12. Months up to 2024-01 are model estimates. The 47 months from 2024-02 are forecasts, driven by observed rainfall to 27 Oct 2026 and average rainfall after that.
- Variables per cell and month: depth to water (m), water-table elevation (m above sea level), ensemble spread (m), and a calibrated 90% range (m).
- Accuracy: typical error about 4.85 m near monitored wells, about 9.42 m at places with no well, and about 10.32 m for forecasts 1 to 5 years ahead. The 90% range held the true value about 84% of the time in training years and about 70% afterwards.
- Depth values run from 0 to 54.3 m, with a median of 20.9 m.

## 5. Functional requirements

Priority: Must (needed for v1), Should (strongly wanted), Could (if time allows).

### Map and selection

- FR-1 (Must): OpenStreetMap base map, opening on the study area, with panning limited to the region plus a margin.
- FR-2 (Must): The study-area outline is always drawn.
- FR-3 (Must): Clicking inside the study area places a marker and a circle of the chosen radius centred on the click. Clicking again moves it.
- FR-4 (Must): Radius slider, 1 to 20 km in 1 km steps, default 5 km. It shows both radius and diameter, and a live count of model cells inside the circle, for example 79 model cells. The circle and heatmap update while dragging (debounced to 300 ms).

### Heatmap

- FR-5 (Must): The heatmap smoothly interpolates the 1 km cell values and is clipped to the circle. No new data is invented below 1 km.
- FR-6 (Must): One fixed colour scale for the whole site, 0 to 55 m depth. Light blue means deep water, dark blue means shallow water. A legend is always visible.
- FR-7 (Should): A toggle to show the raw 1 km cells instead of the smooth version.

### Time

- FR-8 (Must): Month control (slider plus dropdown) covering 2005-01 to 2027-12. The default is the current month.
- FR-9 (Must): A badge shows Model estimate for months up to 2024-01 and Forecast after that.
- FR-10 (Should): A time-series chart for the circle's mean depth across all months, with the forecast period shaded and the 90% range as a band.

### Results panel

- FR-11 (Must): For the selected circle and month, show mean, minimum and maximum depth to water, the mean 90% range (plus or minus metres), the zone number or numbers inside the circle, the number of cells used, and the month with its badge.
- FR-12 (Must): Always show the accuracy line: typical error about 9 m at places without a well and about 10 m for forecasts.
- FR-13 (Must): An About panel lists all six disclaimers from metadata.json, the model version, and the data and OSM attributions.

### Edge cases

- FR-14 (Must): Click outside the study area: show a short message and place nothing.
- FR-15 (Must): Click on a masked cell (foothills, or water above ground): explain why there is no value.
- FR-16 (Must): Circle partly outside the area or partly masked: draw only the valid part and state the share of the circle that has no model data.

### Optional

- FR-17 (Should): Toggles for district, zone and well layers.
- FR-18 (Should): Shareable URL holding latitude, longitude, radius and month.
- FR-19 (Could): Download the circle's cell values as CSV.

## 6. Visual design

The interface uses a restrained, muted palette so the blue heatmap is the only strongly coloured element, with dull orange for every interactive control.

| Role | Colour | Use |
| --- | --- | --- |
| Background | #F5F2EC slight off-white | Page, panels |
| Main | #2F3237 dark grey | Header bar, text, map controls |
| Secondary text | #5C6068 | Labels, captions |
| Borders | #DAD5CA | Dividers, cards |
| Accent | #A85A25 dull dark orange | Buttons, slider handle, circle outline, marker |
| Accent hover | #8F4B1D | Hover and pressed states |
| Accent soft | #EAD9C9 | Selected chips, focus halo |

The heatmap ramp runs from #E3EEF8 (deep water) through #93BCE0 and #3A78B8 to #08306B (shallow water), drawn at about 75% opacity so the map underneath stays readable. Orange text or fills use off-white lettering, which gives roughly 4.5:1 contrast against the accent.

Layout: on desktop, a dark-grey header, a full-height map, and a 340 px off-white side panel holding the sliders, results and chart. On phones the panel becomes a bottom sheet.

Accessibility: both sliders work with the keyboard, all numbers are also given as text so colour is never the only cue, and the blue ramp changes steadily in lightness so it stays readable for colour-blind users.

## 7. Non-functional requirements

- Performance: API response within 500 ms (95th percentile) for a 20 km radius, heatmap redraw within 200 ms, and initial static layers under 1 MB (the five GeoJSON files total about 600 KB uncompressed).
- Browsers: current Chrome, Firefox, Safari and Edge, and screens down to 360 px wide.
- Software: free and open source only (Leaflet, OpenStreetMap, FastAPI, xarray, Zarr, pyproj, proj4js, Turf.js).
- OSM tiles: the attribution (OpenStreetMap contributors) must be visible. OSM's public tile servers are not meant for heavy traffic, so a public launch needs a free tile provider whose terms allow it, or self-hosted tiles.
- Privacy: no accounts or tracking. Click coordinates go only to the site's own API.
- Versioning: the model version (forecast-v1) is shown in the footer, and the data is immutable and cacheable.

## 8. Acceptance criteria

1. Clicking inside the study area draws a circle and a heatmap within one second on a normal connection.
2. For 100 random cells, the value shown equals the NetCDF value exactly.
3. Cell counts at 1, 2, 5, 10 and 20 km radii match expectations (about 3, 13, 79, 314 and 1,260 away from the edge).
4. The Nov 2005, Nov 2018 and Nov 2027 maps match preview.png visually, including dark blue where preview.png shows shallow water.
5. Clicks outside the area, on masked cells, and on circles that cross the edge all behave as FR-14 to FR-16 describe.
6. Every month after 2024-01 shows the Forecast badge, and no screen presents a value as measured.
7. The off-white, dark-grey and orange palette is applied consistently, with the accent used only on interactive elements.

## 9. Risks

- Over-trust in the numbers. The typical error (about 9 to 10 m) is large against a median depth of 21 m. Mitigation: the accuracy line, the plus-or-minus range, and the estimate or forecast badge on every result.
- 1 km smoothness mistaken for detail. Mitigation: the raw-cells toggle and a one-line note under the map.
- Overstated range. The 90% range is calibrated on 2019 readings and held about 84% (later years about 70%), so the label says calibrated range and never says 90% sure.
- Forecast months depend on assumed average rainfall after 27 Oct 2026. The About panel says so.
- Public OSM tile policy, covered under section 7.

## 10. Decisions and open items

1. Decided: no S, T or pumping values are exported from the model, so the results panel shows the zone number only.
2. Decided: the site runs on localhost for now. A hosting provider is chosen later.
3. Decided: OpenStreetMap standard tiles for local use. Revisit the tile source before any public launch.
4. Still open: whether a 20 km maximum radius is enough. It stays the default until someone objects.
