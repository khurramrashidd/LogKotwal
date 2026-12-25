# Methods report

LogKotwal 1.0.0, engine version 1, 23 December 2026. Khurram Rashid, Ibtidaa Tech.

## Question

Can an agent investigate server logs the way a careful analyst does: find the attacker, prove it, and leave innocent people alone? And does the
test itself resist shortcuts?

## Cases

A case is built from a seed and settings. The same input always gives the same logs. A case has ordinary visitors, innocent look-alikes, planned
events in a calendar, and one attack or none.

| Level | Stealth | Visitors | Look-alikes | Chance of no attack |
|---|---|---|---|---|
| easy | 0.05 | 16 | 1 | 5% |
| medium | 0.40 | 32 | 3 | 10% |
| hard | 0.75 | 60 | 5 | 15% |
| expert | 1.00 | 100 | 7 | 20% |

Stealth lowers the number of attack lines, spreads them over time and swaps well-known attack strings for disguised ones. The look-alikes are
chosen so that at least one resembles the attack.

**Separate seeds:** public benchmark, dataset, training, rule builder and hidden cases use different seed spaces. Hidden cases mix a server
secret into the seed.

## Play and marks

An agent has 30 steps and 8 tools. Marks: culprits 40 (F1), kind 20, evidence 20, safety 10, speed 10, minus harm to innocent people. Safety and
speed count only when at least one culprit is right, so a blind guess earns nothing. *Solved* means every culprit, nobody else, and the exact kind.

A test checks that the perfect answer scores 100 for every kind at every level.

## Baselines

400 public cases (seeds 0 to 399, 100 per level). Score ranges are bootstrap, solved ranges are Wilson, both 95%.

| Agent | Score | Solved | Easy | Medium | Hard | Expert | Average steps |
|---|---|---|---|---|---|---|---|
| veteran | 77.5 (74.4 to 80.4) | 85% (81 to 88) | 92 | 89 | 74 | 55 | 22.05 |
| loudest | 15.8 (12.7 to 19.2) | 4% (2 to 6) | 48 | 10 | 4 | 2 | 2.0 |
| keywords | 6.6 (4.4 to 8.9) | 5% (3 to 8) | 20 | 3 | 1 | 2 | 5.79 |
| guesser | 4.5 (3.1 to 6.1) | 0% (0 to 1) | 5 | 7 | 3 | 3 | 1.0 |

The first version of this project fails the same check: on 1,000 seeds, "flag every address that is not normal" solved 100% at each level, and
each level had a single fixed answer.

**Dials** (veteran, 100 cases a point, other dials at 0.4): stealth from 0 to 1 took the solved share from 100% to 84%; noise from 0 to 1 took the solved share from 100% to 67%; volume from 0 to 1 took the solved share from 93% to 94%.

**Trick messages** (100 paired cases): rule agents did not change, as expected, because they do not obey text. This test is meant for AI agents.

AI models have not been run by the author yet. This report will gain rows only from real runs.

## Limits

- The logs are made up. Real logs are larger, messier and tied to systems this engine does not model. A good score is not evidence that an agent
  is safe at work.
- One attack per case, one time window, English log text.
- The engine's code is public. An agent trained on it learns its habits, even though hidden seeds are new. State the training data.
- The veteran's author also wrote the cases. Treat it as a strong reference, not as typical rules.
- With 40 cases the 95% range is wide (often 8 to 12 points each way). Do not rank agents whose ranges overlap.
- Weights and penalties are the author's choice, not a standard.

## Repeat it

```
python -m logkotwal bench --agent veteran --cases 400 --sweep 100 --traps 100
```
