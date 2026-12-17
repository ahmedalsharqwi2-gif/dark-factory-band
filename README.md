# Dark Factory: three agents that build software together

An entry for the **Dark Factory Hackathon** (Starfield Labs x BAND, December 2026).

This repository is the output of a small software factory that runs inside **BAND**: three
coding agents with separate mandates, working in one room, planning, implementing and
reviewing each other's work. A human dispatches the job once. After that the agents talk to
each other, and the only thing that counts as finished is a commit that another agent has
checked.

## What is in here

| Path | What it is |
| --- | --- |
| `mandates/` | One mandate per seat: what that agent is for, its harness and model, and the rules it works under. |
| `stage-1/` | The service the factory builds: source, a `Dockerfile`, and a `RUN.md` with the exact build and start commands. |
| `FACTORY.md` | How the factory is wired: seats, transport, the evidence rule, and what went wrong. |

## Run the service

```sh
docker build -t exposure-stage1 stage-1/
docker run -p 8080:8080 -e PORT=8080 exposure-stage1
```

Or without Docker, if you have Python 3.11 or newer:

```sh
cd stage-1 && PORT=8080 python app.py
```

The service answers `GET /health` with `200`. Everything else is the Exposure API described
in the challenge specification.

## Check it the way the judges do

The challenge ships a harness. From a checkout of
`band-ai/starfield-buildathon-2026`:

```sh
python -m harness run --track exposure --stage 1 --base-url http://127.0.0.1:8080
```

## How the AI is used

Three agents, each a BAND seat with its own mandate file and its own model configuration:

- **Architect** reads the specification, writes the plan, and hands work out. It does not write code.
- **Implementer** writes the code, runs it, and commits. It reports a commit hash or nothing.
- **Auditor** independently re-runs the checks against the committed revision. It can reject work.

They coordinate by `@mention` in a single BAND room. The room transcript is the record of who
asked for what and who checked it. No human edits the code between the dispatch and the
commit: if a line is in `stage-1/`, an agent wrote it and another agent accepted it.

The evidence rule the factory runs under: **a work item is done when its commit hash is in the
room and the auditor has verified that revision**. A message that says "done" without a commit
is treated as a failed item, not a finished one.
