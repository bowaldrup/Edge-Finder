# Edge finder

Searches betting angles, then tries to kill every one it finds. The page shows how many survive next to how many pure luck leaves.

## Run it on GitHub

1. Put these files in a repo, keeping `.github/workflows/daily.yml` in that folder.
2. Settings > Pages > deploy from the main branch.
3. Actions > Daily edge check > Run workflow. After that it runs every morning.

## Run it on a computer

    pip install numpy pandas
    python run_nfl.py            # needs data/games.csv from nflverse/nfldata
    python collect_nba.py 2026-10-20
    python run_nba.py
    python page.py

## Status

- NFL: run on real odds, 2006 to 2026.
- NBA props: tested only against made-up data. The Kalshi and ESPN calls have not been run live. The first run may need a fix, most likely the four series names at the top of `collect_nba.py`.
- `data/unmatched.csv` lists props whose player had no box score.

The rules (150+ bets, 5% return, hide the last third) are at the top of `engine.py` and `run_nfl.py`. Changing them after seeing results brings the luck back in.
