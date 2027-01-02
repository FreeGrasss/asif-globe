#!/bin/bash
# a second and third lane beside the first: LANE=b bash /tmp/lane2.sh start|wait [files]; writes /tmp/probe_$LANE.sh there, the output comes back in /tmp/to_$LANE
L=${LANE:-b}; W=/tmp/lookwt_$L; R=FreeGrasss/asif-charts-demo
if [ "$1" = start ]; then shift
  [ -d $W ] || { git clone -q -b look https://github.com/$R.git $W; cd $W; git checkout -q -b lane-$L; sed -i "s/group: try,/group: try-$L,/; s/git init -q -b try-output /git init -q -b try-output-$L /; s/{{ github.repository }}.git\" try-output/{{ github.repository }}.git\" try-output-$L/; s/timeout-minutes: 170/timeout-minutes: 170/" .github/workflows/try.yml; grep -n "try-" .github/workflows/try.yml; }
  cd $W; cp /tmp/probe_$L.sh tools/probe.sh; echo 'bash ../tools/probe.sh > probe.csv 2>&1' > tools/try.txt; [ -n "$1" ] && cp "$@" tools/; git add -A; git commit -qm "try" --allow-empty; git push -qf origin HEAD:lane-$L; gh workflow run try.yml -R $R --ref lane-$L; sleep 12
  gh run list -R $R --branch lane-$L -L 1 --json databaseId -q '.[0].databaseId' > /tmp/run_$L; echo "run $(cat /tmp/run_$L)"
else
  r=$(cat /tmp/run_$L); for i in $(seq ${2:-34}); do s=$(gh api repos/$R/actions/runs/$r --jq '.status+" "+(.conclusion//"")'); case $s in completed*) break;; esac; sleep 15; done; echo "$r $s"
  case $s in completed*) rm -rf /tmp/to_$L; git clone -q --depth 1 -b try-output-$L https://github.com/$R.git /tmp/to_$L; git -C /tmp/to_$L log -1 --format=%cd;; esac
fi
