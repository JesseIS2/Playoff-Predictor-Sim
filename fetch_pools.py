"""Grow the name pools from outside sources (same as the app's Name pools panel).

    python fetch_pools.py --nflverse                     # ~900 retired NFL QBs
    python fetch_pools.py --cfbd 2026 --key YOUR_KEY     # real FBS starters (free key: collegefootballdata.com)
    python fetch_pools.py --import-pfr saved_page.html   # a page or CSV you saved from Pro Football Reference
    python fetch_pools.py --import-cfb saved.html --season 2026   # ...or from College Football Reference

Results are cached in ./pools/ and every new world picks them up. To add them to
a saved world too, pass --world world.pkl.
"""
import argparse
import pickle
from pathlib import Path

from nflsim import pools


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nflverse", action="store_true")
    ap.add_argument("--cfbd", type=int, metavar="SEASON")
    ap.add_argument("--key", help="CollegeFootballData.com API key (saved to pools/config.json)")
    ap.add_argument("--import-pfr", type=Path)
    ap.add_argument("--import-cfb", type=Path)
    ap.add_argument("--season", type=int, default=pools.real_season())
    ap.add_argument("--world", type=Path)
    a = ap.parse_args()
    hist, starters = [], []
    if a.nflverse:
        hist += pools.fetch_nflverse()
    if a.import_pfr:
        hist += pools.parse_pfr(a.import_pfr.read_text(encoding="utf-8", errors="replace"))
    if a.cfbd:
        key = a.key or pools.get_config().get("cfbd_key")
        if not key:
            raise SystemExit("Need --key (free at collegefootballdata.com)")
        pools.set_config(cfbd_key=key)
        starters += pools.fetch_cfbd(a.cfbd, key)
    if a.import_cfb:
        starters += pools.parse_cfbref(a.import_cfb.read_text(encoding="utf-8", errors="replace"), a.season)
    if hist:
        print(f"Historical names: {len(hist)} found, {len(pools.save_historical(hist))} now cached")
    if starters:
        print(f"College starters: {len(starters)} found, {len(pools.save_starters(starters))} now cached")
    if a.world and (hist or starters):
        w = pickle.loads(a.world.read_bytes())
        print(f"Added to {a.world}: {w.add_historical(hist)} historical, {w.add_real_starters(starters)} starters")
        a.world.write_bytes(pickle.dumps(w))


if __name__ == "__main__":
    main()
