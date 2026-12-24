# asif-globe

The numbers for [the globe](https://freegrasss.github.io/asif-charts-demo/globe.html) of ASIF Charts, the companion site of the Arctic Sea Ice Forum.

- `globe.py` makes them, in six parts: the weather (NOAA GFS), the same from ECMWF, Canada and the UK Met Office, the sea (NOAA) and the gases (NASA GEOS-CF). The top of the script explains the pictures.
- `carry.py` keeps the last pictures of a part that failed.
- `.github/workflows/globe.yml` runs both four times a day and publishes the result with GitHub Pages. Nothing of it is kept in git.

The page itself (`globe.html`, `globe.js`) and the rules for this project (`CLAUDE.md`) are in [asif-charts-demo](https://github.com/FreeGrasss/asif-charts-demo).
