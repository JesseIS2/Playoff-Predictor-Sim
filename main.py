"""NFL + NCAA quarterback management sim.

Examples:
    python main.py                       # one season, new world
    python main.py --seasons 5 --seed 7  # five seasons, reproducible
    python main.py --save world.pkl      # save to continue later
    python main.py --load world.pkl --seasons 2
"""
import argparse
import pickle
from pathlib import Path

from nflsim.world import World
from nflsim import report, dashboard


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seasons", type=int, default=1)
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--start-year", type=int, default=None, help="default: the current real season")
    ap.add_argument("--load", type=Path)
    ap.add_argument("--save", type=Path)
    ap.add_argument("--reports", type=Path, default=Path("reports"))
    ap.add_argument("--quiet", action="store_true", help="only print champions")
    ap.add_argument("--dashboard", type=Path, default=Path("dashboard.html"),
                    help="interactive HTML dashboard covering every season simulated so far")
    args = ap.parse_args()

    if args.load:
        world = pickle.loads(args.load.read_bytes())
    else:
        world = World(seed=args.seed, start_year=args.start_year)

    args.reports.mkdir(exist_ok=True)
    for _ in range(args.seasons):
        s = world.run_season()
        path = args.reports / f"season_{s['year']}.md"
        path.write_text(report.markdown(world, s), encoding="utf-8")
        if args.quiet:
            print(f"{s['year']}: SB {s['playoffs']['champion']} | CFP {s['college']['champion']}")
        else:
            print(report.console(world, s))
            print(f"  full report: {path}\n")

    dashboard.write(world, args.dashboard)
    print(f"Dashboard: {args.dashboard.resolve()}")

    if args.save:
        args.save.write_bytes(pickle.dumps(world))
        print(f"Saved world (next season: {world.year}) to {args.save}")


if __name__ == "__main__":
    main()
