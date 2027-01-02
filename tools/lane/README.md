# The test lane

Pictures of the live pages on a computer and a phone, and anything that needs the internet, run on a test machine of GitHub (the repository `asif-charts-demo`), because github.io, NOAA and NASA can't be reached from Claude's own workspace. Nothing here is part of the website.

**Pictures of live pages**

    mkdir -p /tmp/lpk2 && cp tools/lane/shots.py tools/lane/jobs.json /tmp/lpk2/      # change jobs.json
    cp tools/lane/lane.sh /tmp/lane2.sh; cp tools/lane/probe_pictures.sh /tmp/probe_e.sh
    tar czf /tmp/pack_live2.tgz -C /tmp/lpk2 . && cd /tmp
    LANE=e bash /tmp/lane2.sh start /tmp/pack_live2.tgz      # always a whole path
    LANE=e bash /tmp/lane2.sh wait 30                        # the pictures come in /tmp/to_e, the text in probe.csv

A job: `name`, `size` (`pc`, `phone`, `wide`, `small`), `page`, `steps` (`wait 9000`, `shot` = the map, `page` = the window, `whole` = the whole page, `click x y`, `dbl x y`, `tap x y`, `drag x0 y0 x1 y1`, `wheel x y d`, `press <css>`, `story <key>` = every sentence, or JavaScript), and `"stage": "main"` for a page without a globe.

To try files that are not live yet: put them in `pack/asif-globe/...` or `pack/site/...` beside `shots.py`; they are laid over the live ones.

**Anything else**: write `/tmp/probe_<letter>.sh` (it runs in the folder `charts` of `asif-charts-demo`, files that you send along are in `../tools`; what it prints goes to `probe.csv`; png, jpg, csv and json come back, webp does not), then `LANE=<letter> bash /tmp/lane2.sh start [files]`. Letters b to h can run beside each other. `probe_live.sh` is an example: looks whether files are live.
