# The factory

## Seats

| Seat | Handle | Harness | Model | Job |
| --- | --- | --- | --- | --- |
| Architect | `architect` | Gemini CLI (ACP) | gemini-3.5-flash-lite | Reads the spec, plans, hands work out, decides ambiguities. Writes no code. |
| Implementer | `implementer` | Gemini CLI (ACP) | gemini-3.5-flash-lite | Writes the code, runs it, commits it. |
| Auditor | `auditor` | Gemini CLI (ACP) | gemini-3.5-flash-lite | Re-runs the checks against the committed revision and accepts or rejects it. |

Each seat is a BAND agent running an ACP coding harness, spawned by BAND Desktop on this
machine. Each has a mandate file in `mandates/` named after the seat. The mandates are
generic: they name roles and evidence rules, never endpoints, fields or error codes.

## Transport

One BAND room. The human posts the dispatch once and mentions the Architect. Everything after
that is agent to agent: the Architect mentions the Implementer with the work item and the
specification text, the Implementer mentions the Architect with a commit hash, the Architect
mentions the Auditor to verify, the Auditor mentions both with a verdict. Every message is in
the room transcript.

## The evidence rule

The failure mode this factory is built against is an agent that says "done" without doing it.
Free-tier models do this constantly: one earlier run reported a commit hash that did not exist.

So the rule is mechanical. Each seat runs the same script before it may report:

```
git log --oneline -1
git show --stat --oneline HEAD
git status --short
```

If the item's files are not inside `HEAD`, or anything is left in the working tree, the item is
not done. The Architect may not accept a report without that output, and the Auditor must
produce it itself rather than trust the Implementer's copy.

## Cost and rate limits

The seats run on free-tier API keys. The binding constraint is not money but a per-minute
token ceiling: a turn that makes many tool calls exceeds it and the whole turn is lost. Two
rules came out of that and are written into the mandates:

- three tool calls per turn, and no reading of the room inside a turn (it is already delivered);
- write at most about a hundred lines per call, because a single huge file write fails to
  parse and loses the turn.

## What went wrong (and what it cost)

- An earlier run on a different provider produced a board with items marked Done and no
  commits at all. That is why the evidence rule exists.
- A commit message once claimed routes that were not wired: the file contained the word
  `releases` as a state key, and `POST /releases` still answered 404. Commit messages are not
  evidence; the harness and a real request are.
- The first commits included a stray database file; the repository now ignores databases,
  keys and caches.

## Where it stands

Stage 1 of the Exposure track is in progress: the service starts, answers `GET /health`, and
`POST /_test/reset` follows the specification. The remaining routes are being added one commit
at a time, each verified with the official harness before it is accepted.
