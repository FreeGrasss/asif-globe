# asif-globe

The numbers for [the globe](https://asif-charts.github.io/globe.html) of ASIF Charts, the companion site of the Arctic Sea Ice Forum.

- `globe.py` makes them, in six parts: the weather (NOAA GFS), the same from ECMWF, Canada and the UK Met Office, the sea (NOAA) and the gases (NASA GEOS-CF). The top of the script explains the pictures.
- `carry.py` keeps the last pictures of a part that failed.
- `.github/workflows/globe.yml` runs both four times a day and publishes the result with GitHub Pages. Nothing of it is kept in git.

The page itself (`globe.html`, `globe.js`) and the rules for this project (`CLAUDE.md`) are in [asif-charts-demo](https://github.com/asif-charts/asif-charts.github.io).

## The new globe (a test, 27 December 2026)

- `ice.py` makes the measured ice of every day (University of Bremen), the ice of every year since 1979 (NSIDC), the height of the sea (NOAA CoastWatch) and the warming since 1880 (NASA GISTEMP), in the folder `ice`.
- `test/` is a page to try it: https://freegrasss.github.io/asif-globe/test/ . It is not on the website and nothing links to it. `globe.js` is `moving.js` of the website with the new maps in it; when Freegrass says it is good, it takes the place of `moving.js`. `earth.webp` and `earth-land.webp` come from `tools/atlas/earth.py` in the main repository.
