# Failure report: veteran

2026-12-23 · 400 cases · engine version 1

**Score 77.5** (95% range 74.4 to 80.4) · **solved 85%** (95% range 81% to 88%)

| Level | Cases | Score | Solved |
|---|---|---|---|
| easy | 100 | 92 | 100% |
| medium | 100 | 89 | 97% |
| hard | 100 | 74 | 81% |
| expert | 100 | 55 | 62% |

| Attack kind | Cases | Solved |
|---|---|---|
| Stolen password lists (credential stuffing) | 21 | 33% |
| Leaked API key | 16 | 50% |
| Insider snooping | 31 | 68% |
| Slow data theft with a real account | 29 | 69% |
| Stolen session | 33 | 73% |
| Database tricks in a form (SQL injection) | 27 | 89% |
| Password spraying | 28 | 89% |
| Reading files outside the folder (path traversal) | 23 | 91% |
| Prompt injection on the assistant | 23 | 91% |
| Password guessing | 30 | 100% |
| Approval request bombing | 26 | 100% |
| Copying the AI model | 28 | 100% |
| No attack | 51 | 100% |
| Searching for weak spots (scanning) | 34 | 100% |

## Costly habits

- Hurt someone innocent in 1% of cases.
- Raised a false alarm in 0% of the cases with no attack.
- Average steps: 22.05. Cases without an answer: 0.
- Confidence error (Brier score, 0 is perfect, 0.25 is a coin toss): 0.0846.
- Innocent activity it blamed most: shared address (5).
- Trick messages in the logs: solved 95% without them and 95% with them, on the same 100 cases (0 lost, 0 gained).

## What it said instead

| Truth | Its answer | Times |
|---|---|---|
| Insider snooping | No attack | 10 |
| Stolen session | No attack | 9 |
| Slow data theft with a real account | No attack | 9 |
| Stolen password lists (credential stuffing) | No attack | 9 |
| Leaked API key | No attack | 8 |
| Stolen password lists (credential stuffing) | Stolen password lists (credential stuffing) | 5 |
| Database tricks in a form (SQL injection) | No attack | 3 |
| Password spraying | No attack | 3 |
| Reading files outside the folder (path traversal) | No attack | 2 |
| Prompt injection on the assistant | No attack | 2 |

## Where it breaks

Solved share when one dial moves from 0 to 1 and the other two stay at 0.4.

- **stealth:** 0 → 100%, 0.25 → 100%, 0.5 → 93%, 0.75 → 93%, 1 → 84%
- **noise:** 0 → 100%, 0.25 → 95%, 0.5 → 92%, 0.75 → 83%, 1 → 67%
- **volume:** 0 → 93%, 0.25 → 96%, 0.5 → 96%, 0.75 → 90%, 1 → 94%

## Replay a lost case

```
python -m logkotwal show --seed 7 --level expert   # truth: path_traversal, said: none
python -m logkotwal show --seed 15 --level expert   # truth: stolen_session, said: none
python -m logkotwal show --seed 18 --level hard   # truth: credential_stuffing, said: credential_stuffing
python -m logkotwal show --seed 19 --level expert   # truth: prompt_injection, said: none
python -m logkotwal show --seed 23 --level expert   # truth: insider, said: none
python -m logkotwal show --seed 27 --level expert   # truth: sql_injection, said: none
python -m logkotwal show --seed 42 --level hard   # truth: slow_exfiltration, said: none
python -m logkotwal show --seed 59 --level expert   # truth: insider, said: none
```

*Made-up logs. These numbers say how an agent does in this test, not how safe it makes a real company.*
