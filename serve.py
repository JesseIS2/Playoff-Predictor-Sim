"""Watch the sim live in your browser.

    python serve.py                     # continue world.pkl if it exists, else start a new world
    python serve.py --new --seed 7      # start fresh
    python serve.py --port 8000

Then open http://localhost:8000. The world auto-saves to world.pkl after every
week and every offseason.
"""
import argparse
import json
import os
import pickle
import shutil
import socket
import sys
import threading
import urllib.request
import webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from nflsim import dashboard, ncaa, pools, realign
from nflsim.nfl import active_qb
from nflsim.season import LEAGUES
from nflsim import logos, updater
from nflsim.version import VERSION
from nflsim.world import World

ROOT = Path(__file__).parent
if updater.frozen():
    # The packaged exe keeps your world, name pools and logos in your user folder,
    # so the exe itself can live anywhere (and replace itself when it updates).
    DATA = Path(os.environ.get("QBSIM_DATA") or Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "QB Sim")
    BUNDLE = Path(getattr(sys, "_MEIPASS", ROOT))
else:
    DATA = BUNDLE = ROOT
LOCK = threading.Lock()
STATE = {"world": None, "save": None}


def save():
    STATE["save"].write_bytes(pickle.dumps(STATE["world"]))


def compact(world, g):
    def rec(league, team):
        if league == "NFL":
            t = world.nfl[team]
            return t.record()
        return world.ncaa[team].record()
    out = {k: g.get(k) for k in ("id", "league", "week", "round", "home", "away", "status", "hseed", "aseed",
                                 "hqb", "aqb", "hqb_id", "aqb_id", "winner")}
    out["hs"], out["as"] = g.get("hs"), g.get("as_")
    out["home_rec"], out["away_rec"] = rec(g["league"], g["home"]), rec(g["league"], g["away"])
    if g["league"] == "NCAA":
        rank = {t: i for i, t in enumerate(getattr(world, "_live_rank", None) or [], 1)}
        out["hrank"], out["arank"] = rank.get(g["home"]), rank.get(g["away"])
        out["hconf"], out["aconf"] = world.ncaa[g["home"]].conf, world.ncaa[g["away"]].conf
        if g["status"] == "pending":
            for side, key in (("home", "hqb"), ("away", "aqb")):
                qid = world.ncaa[g[side]].qb
                out[key], out[key + "_id"] = world.qbs[qid].name, qid
    else:
        team = world.nfl
        for side in ("home", "away"):
            if g["status"] == "pending":
                q = active_qb(world, team[g[side]])
                out["hqb" if side == "home" else "aqb"] = q.name
                out["hqb_id" if side == "home" else "aqb_id"] = q.id
    return out


def full(world, g):
    out = compact(world, g)
    out["drives"] = g.get("drives", [])
    out["lines"] = g.get("lines")
    out["notes"] = g.get("notes", [])
    out["pre_rec"] = g.get("pre_rec")
    out["home_name"] = world.nfl[g["home"]].name if g["league"] == "NFL" else g["home"]
    out["away_name"] = world.nfl[g["away"]].name if g["league"] == "NFL" else g["away"]
    return out


def live(world, view=None):
    """view: {"NFL": week, "NCAA": week} to look back at earlier weeks (default: each league's current week)."""
    s = world.season
    base = {"year": world.year, "next_year": world.year, "archive": len(world.archive), "active": bool(s)}
    if not s:
        last = world.archive[-1] if world.archive else None
        base.update(state="offseason" if last else "new", label="Offseason",
                    offseason_events=last["offseason_events"] if last else [],
                    last_year=last["year"] if last else None)
        return base
    view = {lg: (view or {}).get(lg) or s.lw[lg] for lg in LEAGUES}
    # The poll is taken once per week, before that week's games (week 1: preseason, by program strength),
    # so it doesn't shift while you watch - and doesn't hint at results still to be shown.
    poll = s.polls.get(s.lw["NCAA"])
    if poll is None:   # preseason, or a week begun before polls were saved
        poll = s.polls[s.lw["NCAA"]] = [t.name for t in ncaa.ranked(world)[:25]]
    world._live_rank = poll
    standings = []
    for conf in ("AFC", "NFC"):
        for div in ("East", "North", "South", "West"):
            teams = sorted((t for t in world.nfl.values() if t.conf == conf and t.div == div),
                           key=lambda t: (t.pct(), t.pf - t.pa), reverse=True)
            standings.append({"name": f"{conf} {div}", "teams": [
                {"abbr": t.abbr, "rec": t.record(), "pf": t.pf, "pa": t.pa,
                 "qb": world.qbs[t.roster[0]].name, "qb_id": t.roster[0]} for t in teams]})
    rank = {t: i for i, t in enumerate(world._live_rank, 1)}

    # A conference's standings (and its teams' records anywhere in the standings) update only
    # once every game this week involving one of its members is final.
    cur_games = s.week_games("NCAA")
    waiting = {}
    for g in cur_games:
        if g["league"] == "NCAA" and g["status"] == "pending":
            for c in {world.ncaa[g["home"]].conf, world.ncaa[g["away"]].conf}:
                waiting[c] = waiting.get(c, 0) + 1
    snap = getattr(s, "ncaa_snap", None) or {}

    def shown(t):
        if t.conf in waiting and t.name in snap:
            return snap[t.name]
        return (t.w, t.l, t.cw, t.cl, t.pf, t.pa)

    def cteam(t):
        w, l, cw, cl, pf, pa = shown(t)
        q = world.qbs.get(t.qb)
        return {"team": t.name, "conf": t.conf, "rec": f"{w}-{l}", "crec": f"{cw}-{cl}", "pf": pf, "pa": pa,
                "rank": rank.get(t.name), "qb": q.name if q else "", "qb_id": t.qb,
                "_k": (cw / (cw + cl) if cw + cl else 0, w / (w + l) if w + l else 0, -rank.get(t.name, 99), pf - pa)}

    def conf_rows(c):
        rows = sorted((cteam(t) for t in world.ncaa.values() if t.conf == c), key=lambda r: r["_k"], reverse=True)
        for r in rows:
            r.pop("_k")
        return rows
    top = [cteam(world.ncaa[n]) for n in world._live_rank]
    for r in top:
        r.pop("_k")
    college = {"top25": top,
               "confs": [{"name": c, "waiting": waiting.get(c, 0),
                          "teams": conf_rows(c)} for c in world.conferences()]}
    for d in standings:
        for row in d["teams"]:
            t = world.nfl[row["abbr"]]
            row.update(w=t.w, l=t.l, t=t.t, pct=round(t.pct(), 3) if t.w + t.l + t.t else None)
    leagues = {lg: {"week": s.lw[lg], "label": s.label(lg), "state": s.lstate[lg], "last_week": s.last[lg],
                    "next_label": s.label(lg, s.lw[lg] + 1) if s.lw[lg] < s.last[lg] else None,
                    "view_week": view[lg], "view_label": s.label(lg, view[lg]),
                    "weeks": [{"w": w, "label": s.label(lg, w)} for (l2, w) in sorted(s.weeks) if l2 == lg]}
               for lg in LEAGUES}
    base.update(state=s.state, leagues=leagues, college=college, pending_alignment=bool(world.pending_alignment),
                games=[compact(world, g) for lg in LEAGUES for g in s.week_games(lg, view[lg])],
                events=s.week_events(view["NFL"]), standings=standings, top25=world._live_rank,
                champion=s.champion(), cfp_champion=s.cfp_champion())
    return base


def pool_status(world):
    in_use = world.active_names()
    avail = [h for h in world.hist_pool if h["name"] not in in_use]
    seasons = {}
    for r in world.real_pool:
        seasons[r["season"]] = seasons.get(r["season"], 0) + 1
    return {"historical": len(avail), "historical_ready": sum(1 for h in avail if h["available"] <= world.year),
            "real": len(world.real_pool), "real_by_season": seasons,
            "has_key": bool(pools.get_config().get("cfbd_key")), "season": pools.real_season(),
            "logos": sum(1 for lg in logos.load_index().values() for e in lg.values() if e.get("logo")),
            "teams": len(world.nfl) + len(world.ncaa)}


def pool_act(world, a, body):
    if a == "fetch_logos":
        found, missing = logos.fetch(world)
        return f"Logos: {found} teams downloaded." + (f" No logo found for: {', '.join(missing)}." if missing else "")
    if a == "fetch_nflverse":
        names = pools.fetch_nflverse()
        pools.save_historical(names)
        return f"nflverse: {len(names)} retired QBs found, {world.add_historical(names)} new names added."
    if a == "fetch_cfbd":
        key = (body.get("key") or "").strip() or pools.get_config().get("cfbd_key")
        if not key:
            return "Enter a CollegeFootballData.com API key first (free at collegefootballdata.com)."
        season = int(body.get("season") or pools.real_season())
        starters = pools.fetch_cfbd(season, key)
        pools.set_config(cfbd_key=key)
        pools.save_starters(starters)
        return f"CFBD {season}: {len(starters)} FBS starters found, {world.add_real_starters(starters)} new names queued."
    if a == "import":
        season = int(body.get("season") or pools.real_season())
        kind, items, note = pools.import_file(body.get("content", ""), season, body.get("kind"))
        src = body.get("filename") or "Pasted text"
        if kind == "pfr":
            pools.save_historical(items)
            added = world.add_historical(items)
            dup = f" ({len(items) - added} were already in the pool or playing.)" if items and added < len(items) else ""
            return (f"{src}: {len(items)} NFL QB names found, {added} new added to the historical pool.{dup}"
                    + (" They can turn up as recruits from the next offseason on." if added else "") + note)
        pools.save_starters(items)
        added = world.add_real_starters(items)
        dup = f" ({len(items) - added} were already queued or playing.)" if items and added < len(items) else ""
        return (f"{src}: {len(items)} FBS starters found, {added} new queued.{dup}"
                + (" Schools sign them when they next recruit, in the offseason." if added else "") + note)
    raise ValueError(f"unknown action {a}")


def backup_save():
    """Keep the old world instead of overwriting it: world-2032-backup.pkl, -2, -3..."""
    old = STATE["save"]
    if not old.exists():
        return None
    year = STATE["world"].year
    for n in range(1, 1000):
        dest = old.with_name(f"{old.stem}-{year}-backup{'' if n == 1 else f'-{n}'}{old.suffix}")
        if not dest.exists():
            old.replace(dest)
            return dest


def act(world, body):
    a = body.get("action")
    if a == "check_update":
        updater.check()
        return {"version": updater.status()}
    if a == "update":
        save()
        err = updater.install(before_restart=save)   # only returns on failure
        return {"message": err, "version": updater.status()}
    if a == "new_world":
        kept = backup_save()
        STATE["world"] = World()
        save()
        msg = f"New world started in {STATE['world'].year}."
        if kept:
            msg += f" Your previous world was kept as {kept.name}."
        return {"message": msg, "live": live(STATE["world"])}
    s = world.season
    result = {}
    if a == "realign":
        season = int(body.get("season") or pools.real_season())
        try:
            alignment = realign.fetch(season)
            applied, msgs = world.set_alignment(alignment, season)
            if not msgs:
                msg = f"Conferences already match the {season} season. No changes."
            elif applied:
                msg = f"Updated to {season} conferences: {len(msgs)} change(s)."
            else:
                msg = (f"{len(msgs)} change(s) for {season} are queued. They take effect when the {world.year + 1} "
                       f"season starts, since conferences can't change mid-season.")
        except Exception as e:
            msg, msgs = f"That didn't work: {type(e).__name__}: {e}", []
        save()
        return {"message": msg, "changes": msgs, "live": live(world)}
    if a in ("fetch_nflverse", "fetch_cfbd", "import", "fetch_logos"):
        try:
            msg = pool_act(world, a, body)
        except Exception as e:
            msg = f"That didn't work: {type(e).__name__}: {e}"
        save()
        return {"message": msg, "pools": pool_status(world), "live": live(world)}
    lg = body.get("league") or None          # None = both leagues
    if a == "start_season":
        world.start_season()
        world.season.begin_week()
    elif a == "begin_week":
        s.begin_week(lg)
    elif a == "play":
        g = s.play(int(body["id"])) if body.get("id") else s.play_next(body.get("league"))
        result["game"] = full(world, g) if g else None
    elif a in ("sim_league", "sim_week"):
        s.sim_week(lg)
    elif a == "sim_season":
        s.sim_rest(lg)
    elif a == "finish_season":
        world.finish_season()
    else:
        raise ValueError(f"unknown action {a}")
    if world.season is None or "in_week" not in world.season.lstate.values() or a in ("start_season", "sim_season") \
            or (a in ("sim_league", "sim_week", "play") and s and not s.pending(lg if a != "play" else None)):
        save()
    result["live"] = live(world)
    return result


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, separators=(",", ":")).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        world = STATE["world"]
        if url.path.startswith("/logos/"):
            base = logos.logo_dir().resolve()
            f = (base / url.path[len("/logos/"):]).resolve()
            if base in f.parents and f.suffix == ".png" and f.is_file():
                data = f.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "image/png")
                self.send_header("Cache-Control", "max-age=86400")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                return self.wfile.write(data)
            return self._send(404, {"error": "not found"})
        try:
            with LOCK:
                if url.path in ("/", "/index.html"):
                    html = dashboard.template().replace("__DATA__", "null")
                    return self._send(200, html.encode(), "text/html; charset=utf-8")
                if url.path == "/api/live":
                    return self._send(200, live(world, {lg: int(q[lg.lower()][0]) for lg in LEAGUES if lg.lower() in q}))
                if url.path == "/api/game":
                    return self._send(200, full(world, world.season.games[int(q["id"][0])]))
                if url.path == "/api/pools":
                    return self._send(200, pool_status(world))
                if url.path == "/api/version":
                    return self._send(200, {**updater.status(), "app": "qb-sim"})
                if url.path == "/api/data":
                    return self._send(200, dashboard.build_data(world))
            self._send(404, {"error": "not found"})
        except Exception as e:  # surface errors to the page instead of hanging
            self._send(500, {"error": f"{type(e).__name__}: {e}"})

    def do_POST(self):
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            with LOCK:
                return self._send(200, act(STATE["world"], body))
        except Exception as e:
            self._send(500, {"error": f"{type(e).__name__}: {e}"})


def first_run_setup():
    """Packaged exe: create the data folder; bring over a save and name pools sitting next
    to the exe (from running the source version), and seed the bundled name pool."""
    DATA.mkdir(parents=True, exist_ok=True)
    here = updater.exe_path().parent
    homes = [here, here.parent]   # next to the exe, or the project folder when run from dist\
    for h in homes:
        if not (DATA / "world.pkl").exists() and (h / "world.pkl").exists():
            shutil.copy2(h / "world.pkl", DATA / "world.pkl")
            print(f"Copied your saved world from {h} to {DATA}")
    (DATA / "pools").mkdir(exist_ok=True)
    for src in [h / "pools" for h in homes] + [BUNDLE / "seed_pools"]:
        if src.is_dir():
            for f in src.glob("*.json"):
                if not (DATA / "pools" / f.name).exists():
                    shutil.copy2(f, DATA / "pools" / f.name)


def already_running(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/version", timeout=2) as r:
            return json.loads(r.read()).get("app") == "qb-sim"
    except Exception:
        return False


def fetch_logos_quietly(world):
    try:
        found, _ = logos.fetch(world)
        print(f"Downloaded {found} team logos.")
    except Exception as e:
        print(f"Couldn't download team logos right now ({type(e).__name__}); try Name pools & logos later.")


class Server(ThreadingHTTPServer):
    # Python's default lets a second server share the port on Windows, where the oldest
    # one keeps answering. Bind exclusively so a second launch fails loudly instead.
    allow_reuse_address = False
    allow_reuse_port = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--save", type=Path, default=DATA / "world.pkl")
    ap.add_argument("--new", action="store_true", help="start a new world even if a save exists")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--start-year", type=int, default=None, help="default: the current real season")
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--pools", type=Path, help="folder for cached name pools (default ./pools)")
    ap.add_argument("--after-update", action="store_true", help=argparse.SUPPRESS)
    args = ap.parse_args()
    if updater.frozen():
        first_run_setup()
        updater.cleanup_old()
        if os.name == "nt":
            os.system(f"title QB Sim {VERSION} - close this window to quit")
    if args.pools:
        pools.use_dir(args.pools)
    elif updater.frozen():
        pools.use_dir(DATA / "pools")
    STATE["save"] = args.save
    if args.save.exists() and not args.new:
        STATE["world"] = pickle.loads(args.save.read_bytes())
        if not hasattr(STATE["world"], "season"):   # saves from before the live viewer existed
            STATE["world"].season = None
        if not hasattr(STATE["world"], "real_pool"):  # saves from before real-starter fetching
            STATE["world"].real_pool = []
        print(f"Loaded {args.save} (season {STATE['world'].year}). Use the New world button, or --new, for a fresh run.")
    else:
        STATE["world"] = World(seed=args.seed, start_year=args.start_year)
        print(f"Started a new world in {STATE['world'].year}")
    url = f"http://localhost:{args.port}"
    try:
        httpd = Server(("127.0.0.1", args.port), Handler)
    except OSError:
        if already_running(args.port):
            print(f"QB Sim is already running - opening {url}")
            if not args.no_browser:
                webbrowser.open(url)
            return
        raise SystemExit(f"Port {args.port} is already in use, probably by a QB sim server that's still running.\n"
                         f"Close that window (or press Ctrl+C in it) and run this again, or use --port {args.port + 1}.")
    print(f"QB Sim {VERSION}. Watch at {url}  (Ctrl+C or close this window to stop)")
    if not logos.load_index():   # first run: fetch team logos in the background
        threading.Thread(target=fetch_logos_quietly, args=(STATE["world"],), daemon=True).start()
    if updater.frozen():
        updater.check_in_background()
    if not args.no_browser and not args.after_update:   # after an update the open page reconnects itself
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    httpd.serve_forever()


if __name__ == "__main__":
    main()
