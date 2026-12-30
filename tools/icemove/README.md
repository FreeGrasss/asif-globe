# The ice that visibly moves (test of 30 December 2026)

Freegrass: "I just want to see the ice move more clearly", for the daily Arctic forecast on the globe and on YouTube, "without exaggerating the leads".

- **Data**: AWI AMSR2 ice concentration v110, SIC-LEADS (ice concentration minus a fifth of the lead fraction, 3.125 km), "for free without warranty", ftp.awi.de/sea_ice/product/amsr2/v110, twice a day, both poles, since 2012. Name AWI and Lars Kaleschke. We draw everything ourselves; his animation is his.
- Use only the files of 12 to 24 UTC (`..12_..00`): 30 to 50% of the files of 00 to 12 UTC is filled in from the one before, so ice seems to stand still there.
- `move.py`: the way of the ice from one day to the next, from the pattern itself (blocks, normalized cross-correlation, neighbours help each other, a second finer look). After moving, the pattern of the next day fits with 0.73 to 0.80; without moving 0.29 to 0.55. Beside 3,036 daily steps of drifting buoys (IABP): correlation 0.90, median error 1.7 km a day, speed 13% low.
- `wind.py`: the way of the ice from the wind alone, fitted per place on five weeks: 2% of the wind (10 m, GFS), 27 degrees to the right, plus a slow current. Beside the same buoys 0.90, median error 2.8 km a day, speed 23% low. That is the forecast of the ice. The Navy's model is not needed for it.
- `film.py`, `lines.py`: every hour. The frames of the days around it are moved to that hour and averaged (what is not real ice fades, what is real stays sharp).
- The daily version is `icemove.py` in the main folder (part `ice` of "The globe"); the page moves the ice with it (`trip()` in `test/globe.js`). Antarctica: the pattern is too vague there, so nothing is written and the page keeps the maps of Bremen.
