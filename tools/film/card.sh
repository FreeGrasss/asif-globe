#!/bin/bash
# What the pages have to know about the newest forecast film, as a small file on the branch "daily" (film.json). Runs in film-daily.yml, with GH_TOKEN and GITHUB_REPOSITORY.
set -e; gh api "repos/$GITHUB_REPOSITORY/releases/tags/weather" > /tmp/release.json; python3 tools/film/daily.py card /tmp/release.json /tmp/daily
cd /tmp/daily && git init -q -b daily && git config user.name "github-actions[bot]" && git config user.email "41898282+github-actions[bot]@users.noreply.github.com" && git add -A && git commit -qm "The forecast film of the day" && git push -qf "https://x-access-token:${GH_TOKEN}@github.com/${GITHUB_REPOSITORY}.git" daily
