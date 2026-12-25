# LogKotwal

**Find the attacker in the logs. A practice ground for security analysts, and an honest test for AI agents.**
A product of [Ibtidaa Tech](https://ibtidaatech.com) · *From Beginning to Impact*

**Live app:** https://logkotwal.onrender.com (free Render plan, so the first load after a quiet period can take about a minute)

Every case is a new set of made-up server logs: one attacker (or none), hundreds of ordinary lines, and innocent people who look guilty.
You search, count, look up suspects, name the attacker, cite the lines that prove it, and try not to block a real customer.
Works in **English, Hindi and Urdu**, on phones and computers, without an account.

![Case room](docs/screenshots/case.jpg)

## Why it was rebuilt

The [first version](https://github.com/khurramrashidd/hackathon-env) was a hackathon environment. Checked on 1,000 seeds, it had a hidden
weakness: each level had one fixed answer, and the rule "block every address that is not normal" solved **100%** of all three levels.
It could not tell a good agent from a bad one. LogKotwal is a new engine where simple rules fail on purpose.

| Agent (400 public cases) | Score | 95% range | Solved | Hurt someone innocent |
|---|---|---|---|---|
| Veteran: the best hand-written rules here | 77.5 | 74.4 to 80.4 | 85% | 1% |
| "Blame the loudest address" | 15.8 | 12.7 to 19.2 | 4% | 83% |
| "Search for attack words" | 6.6 | 4.4 to 8.9 | 5% | 93% |
| Random guess | 4.5 | 3.1 to 6.1 | 0% | 93% |
| AI models | not run yet | | | |

The veteran drops from 92 on easy to 55 on expert. Its rules were written by the author of the cases, so an outsider's rules would probably do
worse. `python -m logkotwal bench --agent veteran --cases 400` repeats its row exactly.

## What is inside

**13 attack kinds in 4 families**, each with innocent look-alikes (16 kinds: a job with an old password, a hostel behind one address, a
backup, a crawler, an approved test, a traveller, crash reports that quote attack words, and more):

- **Log-in:** password guessing, spraying, stolen password lists, approval request bombing
- **Web:** path traversal, SQL injection, scanning
- **Data:** slow theft with a real account, stolen session, insider
- **AI and API:** leaked key, model copying, prompt injection

Techniques carry MITRE ATT&CK v20 or ATLAS numbers. The organisations are made-up Indian ones: a UPI app, a college, a hospital, an online shop and
an AI service, with festival and results-day rushes that look like attacks.

**For people**
- Practice (hints, three difficulty dials, an attacker who comes back), ranked cases, a **daily case** with streaks, story cases
- Full **replay** with a timeline, who was innocent and why, a comparison with rule agents, and a match against an AI
- 8 lessons, **rule builder** tested on 100 fresh cases, 15 interview questions, badges, skills and honest-confidence check
- **Contests** with a code for a class or team, CSV results; a **practice certificate** that anyone can check online
- **Check your own log** (Apache, Nginx, SSH), latest breaches, bugs that attackers use now, **CERT-In report** practice with PDF
- Coach in English, Hindi, Urdu and Hinglish; share card for WhatsApp

**For AI**
- A real **OpenEnv 1.x** environment, a benchmark with 95% ranges, difficulty sweeps, trick-message test, calibration, one-page failure report
- **Leaderboard** where submitted agents play hidden cases on the server and the server marks them
- MCP server, plugin kit, labelled dataset, Colab training notebook

## How a verdict is marked

| Part | Marks | Rule |
|---|---|---|
| Culprits | 40 | F1 of the named attackers |
| Kind | 20 | exact kind; half for the right family |
| Evidence | 20 | up to 5 cited lines that show the attack, times the share that is right |
| Safety | 10 | nobody innocent blocked or blamed |
| Speed | 10 | full up to 6 steps, falling to 0 at 30 |

Harm to innocent people is then taken off (5 to 30 each, at most 50). Details and limits: [docs/METHODS.md](docs/METHODS.md).

## UN Sustainable Development Goals

| Goal | How LogKotwal serves it |
|---|---|
| **SDG 9: Industry, Innovation and Infrastructure** (target 9.1) | People and tools that notice attacks early keep digital services reliable. |
| **SDG 16: Peace, Justice and Strong Institutions** (targets 16.4, 16.6) | Less cyber crime, and honest, timely incident reports. |
| **SDG 4: Quality Education** (target 4.4) | Free, practical job skills in three languages. |

This is our own mapping, not reviewed by the United Nations.

## Run on your computer (Windows CMD)

```
cd LogKotwal
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
pytest -q
set LOGKOTWAL_DEV_LOGIN=1
python app.py
```

Open http://127.0.0.1:5000. `LOGKOTWAL_DEV_LOGIN=1` adds test sign-in buttons on your own computer; it is ignored on Render.

## Test an AI model

```
set GROQ_API_KEY=your-key
python -m logkotwal bench --service groq --cases 40 --gap 3
```

Services: `groq`, `openrouter`, `gemini`, `huggingface`, `cloudflare`, `ollama` (your own computer, no key), or `--base-url` with any OpenAI-style
service. Add `--sweep 20 --traps 20` for the research charts. The result is saved in `results/`. **Commit the JSON file and the website shows
the row.** One case can take up to 30 AI calls, so watch your free limits.

## OpenEnv

```python
from logkotwal.client import LogKotwalEnv
from logkotwal.models import AnalystAction

with LogKotwalEnv(base_url="http://localhost:8000").sync() as env:   # or https://logkotwal.onrender.com/env
    first = env.reset(seed=7, level="hard")
    step = env.step(AnalystAction(tool="count", by="ip", status="401"))
```

Start it alone with `uvicorn server.app:app --port 8000`, or with `server/Dockerfile`. The website serves the same environment under `/env`.
`openenv validate --url` passes. The reward is 0 until the verdict, then the score from 0 to 1. The state never holds the answer.

## MCP server

`python mcp_server.py` gives Claude Desktop, Claude Code, VS Code or Cursor 11 tools to play cases, check a log and test rules.

```json
{"mcpServers": {"logkotwal": {"command": "C:\\path\\to\\LogKotwal\\.venv\\Scripts\\python.exe",
                               "args": ["C:\\path\\to\\LogKotwal\\mcp_server.py"]}}}
```

## Deploy on Render

New Web Service from this repository, free plan:

| Setting | Value |
|---|---|
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn app:app --host 0.0.0.0 --port $PORT` |
| Health check path | `/healthz` |

Run **one instance and one worker**: cases that are being played live in memory. The OpenEnv part loads only when someone opens `/env`.

| Variable | Default | Meaning |
|---|---|---|
| `SECRET_KEY` | made and stored by the app | set your own long random text: it keeps sign-ins, share links and hidden cases stable |
| `FIREBASE_SERVICE_ACCOUNT`, `FIREBASE_WEB_CONFIG` | none | Google sign-in and permanent data (shared `ibtidaasdg` project, under `apps/logkotwal/`) |
| `GROQ_API_KEY`, `GEMINI_API_KEY` (also `_2`, `_3`), `OPENROUTER_API_KEY`, `CLOUDFLARE_ACCOUNT_ID` + `CLOUDFLARE_API_TOKEN`, `POLLINATIONS_API_KEY` | none | coach fallbacks, and the AI opponent |
| `LOGKOTWAL_ADMIN_EMAILS` | khurramrashid0786@gmail.com | comma-separated admin Google accounts |
| `LOGKOTWAL_MAX_GAMES` | 120 | cases kept in memory |
| `LOGKOTWAL_RUN_CASES` | 40 | hidden cases in one leaderboard run |

Without Firebase the app uses SQLite, which Render's free plan wipes at every restart: leaderboard entries, contests and certificates would be lost.

## Privacy and safety

- Defence only. The logs are invented and use addresses reserved for documentation. Attack strings are the plain, well-known signs that
  defenders learn; there is no working attack tool.
- Logs you check and reports you write are read in memory and never stored. The log check uses rules, not AI.
- Accounts store a name, a scrambled code (not the email) and results. Download or delete them at any time.
- Coach messages go to free AI services; the page says so.
- The certificate says on its face that it is unsupervised practice, not an accredited qualification.
- Visitors cannot run code: rules are built from fixed fields, and plugins load only from this repository.

## Sources (checked on 23 December 2026)

CERT-In Directions of 28 April 2022 · MITRE ATT&CK v20 and ATLAS (© The MITRE Corporation, used with permission) ·
[Have I Been Pwned](https://haveibeenpwned.com) breach list, CC BY 4.0 · CISA Known Exploited Vulnerabilities, CC0 ·
[OpenEnv](https://github.com/openenv/OpenEnv), BSD-3-Clause · Noto fonts, SIL Open Font License

## Project structure

```
app.py                  one server: website + /env
logkotwal/
  world, benign, attacks, case    the case engine
  episode, score                  tools and marks
  agents, bench, report           rule agents, AI agent, benchmark, failure report
  openenv_env, models, client     OpenEnv
  rules, logread, feeds, coach    rule builder, log check, breaches, coach
  game, services, store, web      games in memory, accounts and boards, storage, pages
server/                 OpenEnv server alone, with Dockerfile
plugins/                your own attack kinds (docs/PLUGINS.md)
results/                measured results shown on the website
notebooks/              Colab training notebook
tests/                  113 tests
```

## Licence

© 2026 Ibtidaa Tech. All rights reserved. The code is here to read. To use, copy or change it, ask ibtidaatech@gmail.com
first. Parts made by others keep their own licences. See [LICENSE](LICENSE).

Built by [Khurram Rashid](https://www.linkedin.com/in/khurramrashidd), Ibtidaa Tech · ibtidaatech@gmail.com
