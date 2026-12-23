# Add your own attack kind

1. Copy `plugins/otp_flood.py` to a new file in `plugins/`.
2. Change the class: `kind` (a short name), `family` (`login`, `web`, `data` or `ai`), `title`, `technique`, `sign`, `fix`.
3. In `run(self, w, stealth)` write the log lines and return the guilty actor.
4. Check it: `python -m logkotwal plugins`, then `python -m logkotwal show --kind your_kind --level hard --answer`.

Useful helpers in `run`:

| Call | What it does |
|---|---|
| `self.source(w, stealth)` | a fresh attacking address |
| `self.guilty(w, [ip], user, note)` | registers the attacker; `note` is shown in the replay |
| `w.person(role, hours, mfa)` | a made-up account |
| `w.spread(n, start, end)` | n times inside the case (0 to 1) |
| `w.log(...)`, `w.login(...)` | writes a line; use `bad=True` on lines that prove the attack |
| `lerp(loud, quiet, stealth)` | a number between the loud and the quiet version |

Rules: use only `w.rng` for randomness, so a seed repeats the case. Keep every organisation, person and address made up. Write signs that
defenders should learn, not working attack code.

Plugin kinds are played only when chosen by name, so they never change random cases or benchmark scores.
