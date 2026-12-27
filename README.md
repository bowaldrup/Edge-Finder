# Edge finder

Searches betting angles, then tries to kill every one it finds. The page shows how many survive next to how many pure luck leaves.

## Run it on GitHub

1. Put these files in a repo, keeping `.github/workflows/daily.yml` in that folder.
2. Settings > Pages > deploy from the main branch.
3. Actions > Daily edge check > Run workflow. After that it runs every morning.

## Run it on a computer

    pip install numpy pandas
    python collect_espn.py nhl && python run_games.py nhl     # also nba, mlb, cfb, cbb
    python collect_soccer.py && python run_games.py soccer
    python run_nfl.py                                         # needs data/games.csv from nflverse/nfldata
    python collect_nba.py 2026-10-20 && python run_nba.py     # NBA player props
    python page.py

`daily.sh` runs all of it. Each sport's output is in `logs/`.

## Tracker

`tracker.html` is a forward test. The surviving angles were locked in `data/angles.json` on day one. Each daily run logs today's matching picks to `data/picks.csv` before the games start, then grades them the next day. Don't edit either file; to start over, delete both.

## Notes

- ESPN's feed has no manual and can change anytime, so everything pulled is saved in `data/`.
- Angles are general (price, form, rest, streaks, totals). Starting pitchers, goalies and injuries are not included.
- `data/unmatched.csv` lists props whose player had no box score.

The rules (150+ bets, 5% return, hide the last third) are at the top of `engine.py` and `run_nfl.py`. Changing them after seeing results brings the luck back in.
