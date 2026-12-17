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

## Where it stands (17 December 2026)

Honest numbers, from runs on this machine with free-tier API keys:

- The service starts, answers `GET /health`, and `POST /_test/reset` follows the specification.
- `POST /releases` is wired and answers `401 unauthenticated` to a request with no token, which
  is what the specification asks for.
- Against the official harness, **2 of the 8 stage-1 checks pass**. The rest fail with 404 on
  routes that are not written yet: `POST /advisories`, `POST /advisories/{id}/exploited`,
  `POST /deployments/{id}/changes`, `POST /deployments/{id}/scans`, `POST /tokens`, `POST /plans`,
  `GET /exposures`, `GET /summary`.
- Commits in this repository are real and each one was checked with the gate script before it was
  accepted. Nothing here was written by hand between a dispatch and a commit.

### What limits it

The seats run on free-tier keys. A BAND turn sends the whole room and the tool schema with every
call, about 30-34k tokens, and one turn can make a dozen calls. The free tier allows 250,000 input
tokens per minute per project, and under load the model answers `503 high demand`, which makes the
harness retry and spend the budget again. In practice a seat gets a handful of turns before the
provider refuses, and a turn that dies takes its work with it.

Two rules came out of that and are in the mandates: three tool calls per turn, and at most about
sixty lines written per call. They help, and they do not remove the ceiling.

### What that means

This is a working factory with a partial product, not a finished service. Three seats coordinate,
hand off, commit and review; the reviewer rejects work that has no commit behind it. The service
they have built so far passes the first checks of stage 1 and stops where the quota stopped them.
