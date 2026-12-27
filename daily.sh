#!/bin/bash
# Runs every sport. One failing never stops the rest; each sport's output is kept in logs/.
mkdir -p data logs; fail=""
publish() { python page.py && git add -A && git commit -qm "$1" && git pull -q --rebase -X theirs && git push -q; }
sport() { n=$1; shift; echo "== $n"; ( set -eo pipefail; for c in "$@"; do timeout ${T:-75m} bash -c "$c"; done ) > logs/$n.txt 2>&1 || { fail="$fail $n"; echo FAILED >> logs/$n.txt; }; tail -15 logs/$n.txt; publish "Daily run: $n"; }
sport nfl "curl -fsSL -o data/games.csv https://raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv" "python run_nfl.py"
sport soccer "python collect_soccer.py" "python run_games.py soccer"
for s in nhl nba mlb cfb cbb; do sport $s "python collect_espn.py $s" "python run_games.py $s"; done
sport tracker "python tracker.py"
[ "$GITHUB_REF_NAME" = tracker ] || T=170m sport nbaprops "python collect_nba.py 2026-10-20" "python run_nba.py"
[ -z "$fail" ] || { echo "Failed:$fail"; exit 1; }
