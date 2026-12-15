# NFL + NCAA Quarterback Sim

Simulates full NFL seasons (17 weeks, playoffs, Super Bowl) and every FBS college season (by conference, title games, 12-team playoff). Front offices manage their two-QB rooms by themselves.

## Watch it live

```
python serve.py              # opens http://localhost:8000 and continues world.pkl if there is one
python serve.py --new        # start a fresh world (or use the New world button in the app)
```

The **Live** tab steps through the season one game at a time. After the regular seasons come the conference title games (week 13), the College Football Playoff (weeks 14-17) and the NFL playoffs (Wild Card through the Super Bowl).

- **Following: NFL / College / Both** picks which league the game list, standings and Watch next game follow. Following college gives you its own game list (filter by ranked games, all games or one conference), the Top 25 and conference standings. Games you aren't following, or that the filter hides, are simmed instantly when the sim reaches them.
- **The NFL and college keep separate calendars.** Each league moves to its next week only when all of its games that week are played, and nothing you do in one league plays games in the other. You can play the whole NFL season, then the whole college season, or keep them in step with **Both**. The offseason runs once both are over.
- **Sim rest of week** and **Sim rest of season** act only on the league you're following.
- **Games / Standings** switches between the game view and full standings: NFL divisions (W-L-T, pct, points) and every college conference plus the Top 25. A conference's standings update only once all of its members' games that week are final. The Top 25 poll is taken once a week, before that week's games.
- **Watch next game** plays the next game in the list drive by drive: score, quarter, each drive's QB line, yards, plays and result, then a box score with each QB's game grade and new QB Score. The game list shows it as LIVE with the running score: nothing reveals the result before the final whistle.
- **Click any game** in the list to watch it (if it hasn't been played) or to see and replay it (if it has). Use the week picker to go back to earlier weeks.
- **Auto-play** keeps going game after game and week after week until the season ends. Speed ranges from Slow (1.6 s per drive) to Instant.
- **QB news** shows that week's benchings, injuries and trades. The standings update as games finish.
- After the Super Bowl, **Finish season & run offseason** shows the draft, trades, cuts and college changes. Then start the next season. The other tabs hold the full results of every completed season.

The world saves to `world.pkl` after every week, so you can stop the server and pick up where you left off. A new world starts in the current real season. **New world** keeps the old save as `world-<year>-backup.pkl` rather than deleting it.

## History

The **History** tab has two views, both driven by a team picker:

- **Team timeline:** every QB decision a team has made, newest first, grouped by season and offseason: benchings, trades, cuts, signings, draft picks, emergency signings and retirements. It includes the season in progress. Below it is a season-by-season table with the record, points, playoff result and who started at QB.
- **Records:** switch between **All-time league** and **Franchise**. The league view opens with a year-by-year league history (Super Bowl result, MVP, passing leaders, college champion, and how many benchings, trades, cuts and draft picks each year), then the all-time record book. QBs: single-season, career and single-game passing yards, touchdowns, rating, completion percentage, wins, starts and Super Bowl wins. Teams: best and worst records, points, point differential and single-game marks. It also has an all-time franchise table, then the college side: QB season, career and single-game records, national and conference championships and CFP records for QBs, college team records, and an all-time college programs table. **Franchise** shows the same lists for one team; clicking a team in the franchise table opens it.

## College Football Playoff and polls

The playoff has 24 teams. Every conference champion gets in, and the rest are at-large teams by ranking. Teams are seeded by ranking, seeds 1-8 get a first-round bye, and the first two rounds are played on campus. A season saved mid-way under the old 12-team format finishes in that format.

The Top 25 is taken before each college week and saved, along with a final poll after the national championship that puts the champion at No. 1. Rankings start from each program's expected strength and let results take over as games are played, so one early loss doesn't knock a top team out.

## Players don't age or retire, but their play rises and falls

There are no ages and nobody retires. A QB's skill is made of three parts:

- **His underlying level** grows toward his potential early in his NFL career, then holds near it.
- **A long wave:** everyone runs hot and cold over stretches of several seasons, and the swings are big. Lower-ceiling QBs swing hardest, so a backup can be a good starter for a few years and a star can have a down stretch.
- **Wear from one team:** after 3-5 straight seasons with the same NFL team a QB starts to slip. A trade or signing elsewhere stops it, but he takes a few seasons to get back to his best.

Teams react, but patiently: the current starter gets a big edge, so a QB has to be clearly better to take the job; teams shop free agency less often; and there are at most 3 offseason and 2 deadline trades. A typical starter keeps the job about 3 seasons, and some teams keep a QB for decades. An offseason change of starter shows up in the news as a benching "after camp".

**College:** every college QB improves each season, and his ceiling rises with him. **The draft is the only way from college to the NFL.** A QB his program moves on from (or whose school leaves FBS) leaves football and his name goes back to the recruiting pool ("Out of football"). A school never replaces its real-life starter through recruiting, so he stays until he's drafted.

## Team logos

**Name pools & logos → Download team logos** saves a small logo for every NFL team and college program, plus dark-background versions and team colors, from ESPN's public team feeds into `pools/logos/`. The page shows them in game lists, the scoreboard (with each team's colors), standings, brackets, rosters and History. The offline dashboard embeds them. Run it again after realignment adds new schools.

## QB protections

- **Rookie grace period:** a drafted QB gets his first 3 or 4 seasons (decided at the draft) to prove himself. He starts when healthy, and his team can't bench, cut or trade him, or draft another QB to replace him.
- **Real-life college starters:** a school keeps its real-life starter; recruiting never replaces him. He can still be drafted. Fetching a newer season of real starters for that school lifts the protection.

## Conference realignment

**Conferences** (in the Live tab) reads the real FBS conference membership for a season from ESPN's public standings (no key needed). Schools that changed conferences move, schools promoted from FCS join as low-prestige programs with a new QB, and schools no longer in FBS leave. A departing school's QB goes to NFL free agency if he's pro-ready; otherwise his name returns to the pool. During a season the update is held until the next season starts.

## Name pools

New college recruits get real names. A recruit's talent is rolled separately and never depends on the name, so a "Ryan Leaf" recruit is as likely to be great as a "Joe Montana" one. Names come from:

- **This school's real starter**, if you've fetched one. A school takes its own real QB first, and other schools give real starters extra weight, so each year's actual starters show up quickly.
- **NFL free agents** who didn't make a roster.
- **Retired NFL QBs**: 374 built in. Click **Name pools → Download retired QBs from nflverse** to add about 575 more (every QB from the 1970s on, from open data on GitHub).

Pro Football Reference and College Football Reference block automated downloads. To pull from them, save a page in your own browser and import the file in the **Name pools** panel:

- **Deeper history:** save PFR's Quarterback Index or any passing table, or use its CSV export.
- **Real college starters:** save College Football Reference's season passing page or its CSV export. Each FBS school's passer with the most attempts is queued.
- **Automatic college starters:** with a free CollegeFootballData.com API key, **Fetch FBS starters** does the same for any season.

Fetched names are cached in `pools/` and reused by every new world. They're also added straight to the world you have open. The same functions work from the command line: `python fetch_pools.py --help`.

## Fast mode (no watching)

```
python main.py --seasons 10 --seed 7    # ten seasons, repeatable
python main.py --load world.pkl --seasons 1
python tests/check_invariants.py        # 60-season consistency check
```

## How it works

| Piece | Where | Summary |
|---|---|---|
| Season stepper | `nflsim/season.py` | The calendar. It builds each week's games (including bracket games from earlier results), runs pre-week benching and injury checks, and handles end-of-week events (trade deadline, playoff fields). |
| Game sim | `nflsim/engine.py` | Drive by drive, with possessions alternating so each game reads as a log. QB skill plus the team's offense, against the other defense, sets the odds of TD, FG, INT, punt and so on, and produces passing stats. |
| QB Score (the NFL internal metric) | `evaluation.py` | Blends rolling game grades (counted more as starts pile up) with the team's own scouting read, which carries a per-team bias, so teams disagree. |
| Value | `evaluation.py` | QB Score blended with projected future. Contenders weight "now", rebuilders weight youth and potential. |
| Benching | `consider_bench` | From week 4: if the starter's score falls below the team's patience-based threshold and the backup's score beats it by a margin, they swap. |
| Trades | `trade_window` | At the week-9 deadline and in the offseason. Unhappy teams offer a 1-for-1 QB swap plus abstract "trade assets" (future picks). The partner accepts only if its own valuation comes out ahead and its QB room isn't gutted. |
| Cuts / free agency | `free_agency` | Teams fill empty spots, then may cut their weakest QB for a better free agent. Unproven free agents need a bigger edge. |
| Emergency QB | `handle_emergency` | If both QBs are hurt, the team signs the best free agent. It keeps him later only if he outplayed someone. |
| Draft stock (the NCAA internal metric) | `ncaa.update_draft_stock` | Scouting of skill and potential, performance, team record, and conference strength, giving 0-100 plus a projection. |
| Draft | `world._draft` | Bottom-5 teams whose starter is weak or 36+ draft, worst record first. Any college QB can be picked. They cut whichever QB they value least. |
| College tenure | `world._college_turnover` | No class years and no graduation. A college QB stays until he's drafted or his program decides a recruit is a better bet. Most programs don't even look in a given year (the chance rises with the QB's age), and a recruit has to be clearly better. A QB his program moves on from joins NFL free agency only if he's pro-ready (skill 66+). Otherwise his name goes straight back into the pool of names recruits are drawn from. |
| College QBs | `world._scout_recruit` | Mix of real 2025 starters (more likely at strong programs), NFL third-stringers and free agents "reborn" as prospects, and historical NFL QBs: 374 of them, mostly journeymen, backups and busts alongside the legends. Better programs land better prospects. A recruit keeps the name of the person he came from, but is a new 18-year-old with his ratings re-rolled from that QB's legacy. Retired QBs return to the historical pool after 3 seasons. If every pool is empty, a name is generated. |
| Aging | `world._develop_and_age` | Young QBs grow toward their potential, plateau around 29-32, then decline. Retirement odds rise from age 35. |

Rosters and ratings are in `nflsim/data.py` (2025 season, approximate) and are easy to edit.

## The Windows app (QBSim.exe)

`dist\QBSim.exe` is the whole game in one file; no Python needed. Double-click it: a console window opens (close it to quit) and the game opens in your browser. Starting it again while it's running just opens the page.

- **Your data** (world, name pools, logos) lives in `%LOCALAPPDATA%\QB Sim`, not next to the exe, so the exe can sit anywhere. On first run it copies a `world.pkl` found next to the exe (or in the folder above) so you keep your current world.
- **Updates:** at startup the exe checks `UPDATE_URL` (in `nflsim/version.py`). When a newer version is out, a banner offers **Update now**: it saves your world, downloads the new exe, checks its SHA-256, swaps it in and restarts. The page reloads by itself. A failed or corrupted download leaves the current version untouched.

**Publishing an update**
1. Bump `VERSION` in `nflsim/version.py`.
2. Run `python build.py` (needs `pip install pyinstaller`). It writes `dist\QBSim.exe` and `dist\latest.json`.
3. Upload both files to where `UPDATE_URL` and `DOWNLOAD_URL` point. With GitHub Releases: create a release tagged `v<version>` and attach both files.

Updates are published as releases on github.com/JesseIS2/Playoff-Predictor-Sim (a public repository).
