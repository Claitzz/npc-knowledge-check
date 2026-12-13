# NPC Knowledge Check

A local Python utility for checking **explicit fact references** in a fictional
RPG event trace. It flags an NPC referring to a fact before any recorded source
made that fact available to that NPC. This is useful for regression fixtures
that separate the narrator's knowledge from each character's knowledge.

## Try it

Requires Python 3.9+; no packages, accounts, network access or API keys.

```sh
python3 npc_knowledge_check.py examples/ferry_clean.json
python3 npc_knowledge_check.py examples/ferry_leak.json
python3 -m unittest -v
```

On Windows, use `py -3` in place of `python3` if needed. Exit status: **0**
for no violations, **1** for one or more flagged references, **2** for malformed
input or an unreadable file.

## Trace format

Write a UTF-8 JSON object with integer `version: 1` and an `events` array.
Each event has exactly five fields:

| Field | Meaning |
| --- | --- |
| `id` | Unique event identifier. Duplicate IDs or JSON keys are rejected. |
| `kind` | `delivery` records someone learning a fact; `reference` records a claim that relies on it. |
| `tick` | Nonnegative integer on a shared fictional timeline. |
| `npc` | Stable, case-sensitive NPC identifier. |
| `fact` | Stable, case-sensitive fact identifier. |

Use the same unit for every tick in a trace. Array order does not matter. A
delivery must have a **strictly earlier tick** than a reference; put sequential
actions at distinct ticks even if they occur in the same narrated minute.
Repeated deliveries are allowed, and only the earliest matters. Model starting
knowledge as a delivery at tick 0 and references at tick 1 or later.

The checker does not extract claims from prose, infer whether someone could have
guessed, or prove the NPC was told something in a live game. If a character
merely guesses, don't encode it as a knowledge reference. Record direct
observations or previously established knowledge as deliveries. An incomplete
trace can flag a legitimate reference, so correct the record before judging
the scene. The included ferry examples are fictional and are not extracted
from an RPG save.
