"""Download StatsBomb open data and keep one row per shot. Output: data/shots.csv.gz

Usage: python scripts/build_shots.py   (streams about 1,600 match files, saves only shots)
Fields that reveal the outcome (end location, deflection, saves) are deliberately left out.
"""
from __future__ import annotations

import json
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

BASE = "https://raw.githubusercontent.com/statsbomb/open-data/master/data"
COMPETITIONS = [  # (competition_id, season_id)
    (2, 27), (7, 27), (11, 27), (12, 27),  # England, France, Spain, Italy, 2015/16
    (43, 106), (55, 282),                  # World Cup 2022, Euro 2024
]  # Bundesliga 2015/16 is left out: only 34 matches are public, not a full season
OUT = Path(__file__).resolve().parents[1] / "data" / "shots.csv.gz"
POSTS = ((120.0, 36.0), (120.0, 44.0))


def get(path: str, tries: int = 5):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(f"{BASE}/{path}", timeout=60) as r:
                return json.loads(r.read())
        except Exception:
            if attempt == tries - 1:
                raise
            time.sleep(2**attempt)


def inside_triangle(p, a, b, c) -> bool:
    def side(p, q, r):
        return (p[0] - r[0]) * (q[1] - r[1]) - (q[0] - r[0]) * (p[1] - r[1])

    s = (side(p, a, b), side(p, b, c), side(p, c, a))
    return not (min(s) < 0 < max(s))


def shots_of(match: dict) -> list[dict]:
    rows = []
    for e in get(f"events/{match['match_id']}.json"):
        if e["type"]["name"] != "Shot" or e["period"] == 5:  # 5 = penalty shoot-out
            continue
        s, loc = e["shot"], e["location"][:2]
        frame = s.get("freeze_frame")
        opponents = [f for f in frame or [] if not f["teammate"]]
        keeper = [f["location"] for f in opponents if f["position"]["name"] == "Goalkeeper"]
        in_cone = sum(
            inside_triangle(f["location"], loc, *POSTS)
            for f in opponents if f["position"]["name"] != "Goalkeeper"
        )
        rows.append({
            "shot_id": e["id"],
            "match_id": match["match_id"],
            "match_date": match["match_date"],
            "competition": match["competition"]["competition_name"],
            "season": match["season"]["season_name"],
            "minute": e["minute"],
            "team": e["team"]["name"],
            "player": e["player"]["name"],
            "x": loc[0],
            "y": loc[1],
            "shot_type": s["type"]["name"],
            "body_part": s["body_part"]["name"],
            "technique": s["technique"]["name"],
            "play_pattern": e["play_pattern"]["name"],
            "under_pressure": int(e.get("under_pressure", False)),
            "first_time": int(s.get("first_time", False)),
            "defenders_in_cone": in_cone if frame else None,
            "keeper_x": keeper[0][0] if keeper else None,
            "keeper_y": keeper[0][1] if keeper else None,
            "statsbomb_xg": s["statsbomb_xg"],
            "goal": int(s["outcome"]["name"] == "Goal"),
        })
    return rows


def main() -> None:
    matches = [m for c, s in COMPETITIONS for m in get(f"matches/{c}/{s}.json")]
    print(f"{len(matches)} matches", flush=True)
    rows = []
    with ProcessPoolExecutor(12) as pool:
        for i, r in enumerate(pool.map(shots_of, matches, chunksize=4), 1):
            rows += r
            if i % 200 == 0:
                print(i, flush=True)
    df = pd.DataFrame(rows).sort_values(["match_date", "match_id", "minute"])
    OUT.parent.mkdir(exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"{len(df)} shots saved to {OUT}")


if __name__ == "__main__":
    main()
