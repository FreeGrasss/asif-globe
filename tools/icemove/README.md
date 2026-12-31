# The ice that visibly moves (test of 30 December 2026)

Freegrass: "I just want to see the ice move more clearly", for the daily Arctic forecast on the globe and on YouTube, "without exaggerating the leads".

- **Data**: AWI AMSR2 ice concentration v110, SIC-LEADS (ice concentration minus a fifth of the lead fraction, 3.125 km), "for free without warranty", ftp.awi.de/sea_ice/product/amsr2/v110, twice a day, both poles, since 2012. Name AWI and Lars Kaleschke. We draw everything ourselves; his animation is his.
- Use only the files of 12 to 24 UTC (`..12_..00`): 30 to 50% of the files of 00 to 12 UTC is filled in from the one before, so ice seems to stand still there.
- `move.py`: the way of the ice from one day to the next, from the pattern itself (blocks, normalized cross-correlation, neighbours help each other, a second finer look). After moving, the pattern of the next day fits with 0.73 to 0.80; without moving 0.29 to 0.55. Beside 3,036 daily steps of drifting buoys (IABP): correlation 0.90, median error 1.7 km a day, speed 13% low.
- `wind.py`: the way of the ice from the wind alone, fitted per place on five weeks: 2% of the wind (10 m, GFS), 27 degrees to the right, plus a slow current. Beside the same buoys 0.90, median error 2.8 km a day, speed 23% low. That is the forecast of the ice. The Navy's model is not needed for it.
- `film.py`, `lines.py`: every hour. The frames of the days around it are moved to that hour and averaged (what is not real ice fades, what is real stays sharp).
- The daily version is `icemove.py` in the main folder (part `ice` of "The globe"); the page moves the ice with it (`trip()` in `test/globe.js`). Antarctica: the pattern is too vague there, so nothing is written and the page keeps the maps of Bremen.

## How good is the way of the ice? (night of 31 December 2026)

Tried out on two past winters (2024/25 and 2025/26, 194 forecasts), with the forecasts of the wind of those days, beside the way that the ice really went:

| days ahead | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| our forecast is off by (km, median) | 3 | 5 | 7 | 9 to 10 | 12 | 15 |
| the ice itself went (km) | 7 | 13 to 14 | 19 to 21 | 24 to 27 | 28 to 32 | 33 to 37 |

With the wind as it really was it is hardly better, and other winds (NOAA's ensemble, a mean of the two) or other settings bring nothing. So `icemove.py` stays as it is. Every day a forecast is kept and judged afterwards: `score.py`, release `forecasts`.

## New ice, and ice that goes: `newice.py` (night of 31 December 2026)

Freegrass, 01:54: "Lets go around the arctic and cover the important seas, those that will gain most ice, or lose it... Maybe we keep the size of the measured ice, and we just add new ice to it, that we make ourself. Then it's more obvious to see how much has grown. But we can't turn it into a cartoon."

- `newice.py` in the main folder runs after `icemove.py`. For every place of 25 km it gives the chance that there is ice (15% or more) in one to six days. Known on the day itself: AWI's maps of the last ten days, the wind and the temperature that NOAA's GFS expects, the warmth of the sea (NOAA OISST), and how often there was ice there on that date since 2012. The rules are a few hundred small decision trees (`newice.npz`), learned from 1,049 forecasts since April 2021 (`learn/learn.py`).
- Judged on 241 forecasts from July 2025 to December 2026, with rules that were learned until June 2025 only:

| days ahead | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| the whole amount of ice is off by: ours (thousand km²) | 36 | 53 | 61 | 72 | 79 | 95 |
| the usual change for the date | 39 | 60 | 75 | 90 | 101 | 113 |
| nothing changes | 63 | 121 | 173 | 230 | 280 | 340 |
| sea where the edge was wrong: ours | 286 | 356 | 404 | 447 | 487 | 527 |
| nothing changes | 333 | 460 | 551 | 628 | 693 | 758 |

  In December and January: 67 thousand km² off after five days, against 127 and 294. Of the new ice that we draw five days ahead 71% comes, and we find 48% of all the new ice (59% in December and January). The chances are honest: where we said 75%, there was ice in 75% of the cases, and so on for every step.
- **Learn from AWI's own maps only.** The maps that `icemove.py` draws are smoothed with the day after. The first try learned from those, and looked better than it was.
- On the globe (mark "New ice we expect", `youngIn()`, `youngNow()` in `test/globe.js`): the measured ice stays white, new ice is turquoise, ice that will go is orange, the yellow line is the edge on the last map. The forecast is kept every day too (`new<day>` in the release `forecasts`), and `edge()` in `score.py` lays it beside what came.
- Not in it: how thick the ice is, the Antarctic, and lakes.

## The torn map of 30 December 2026
On the morning of 31 December AWI's first file of 30 December had no value for a large part of the American side (the final file still misses 1.3 million km² of ice; 27 December and 4 December miss 1.2). `newice.py` took the nearest sea for that, open water, and so the forecast "grew" 1.3 million km² of ice in five days, 470 thousand in Hudson Bay alone. It stood on the website from 05:24 to 07:44 Brussels time, and in the film of that morning. Since then:
1. `files()` asks AWI for the time of the last five files and fetches them again when they have changed (the first version comes in the early morning, the better one hours later);
2. `filled()` gives a place without a value the value of the day before (up to four days back). For 30 December: Hudson Bay 844 thousand km², the day before 850, without the repair 283;
3. a guard in `newice.py`: when a sea loses more than 150 thousand km² in a day, or the whole Arctic changes by more than 400, there is no new forecast and the last one stays;
4. `WRONG` in `score.py`: the forecast that began with that map is kept, but never judged and never a judge.
When the rules are learned again (January): read the maps with `filled()` there too.
