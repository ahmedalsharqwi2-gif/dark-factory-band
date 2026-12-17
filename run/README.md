# run/ — how the factory is started

These are the operator scripts. They are not part of the submitted service; they are here so the
run can be reproduced. **No key or token is stored in this folder**: every script that needs one
reads it from a file path at run time.

Run them in this order.

| File | What it does |
| --- | --- |
| `up.sh` | Sets the environment (BAND config dir, CLI on PATH) and exports the provider keys from their local files. Source it, do not execute it: `. ./up.sh` |
| `boot.sh` | Starts the BAND daemon (`jamd`) if it is not running and brings the three seats back up. Run first, every session. |
| `provision.sh <repo>` | Recreates the three seats with their working directory set to `<repo>`, creates a fresh room, adds the owner to it, and prints `ROOM=<id>`. Run once per run. |
| `dispatch.sh <room-id> <body-file> [seat]` | Posts the single dispatch in the room as the account owner, with an @mention for the lead seat. This is the one human message. |
| `gate.sh <repo>` | The evidence gate: last commit, the files inside it, and the working tree. Nothing is accepted without its output. |
| `seat-arch.sh` | The Architect seat's spawn command: the coding harness in ACP mode with that seat's model. |
| `seat-impl.sh` | The Implementer seat's spawn command. |
| `seat-audit.sh` | The Auditor seat's spawn command. |
| `final_dispatch.txt` | The exact text of the dispatch that starts a run. |
| `mandates/` | The three mandate files the seats work under (the repository root also has a copy). |

## What has to exist before this runs

- The BAND CLI and daemon on the machine (`band`, `jamd`), signed in as the owner account.
- The coding harness the seats spawn (the seat scripts call it by absolute path).
- Three provider key files at the paths `up.sh` reads. They are not in this repository and must be
  supplied separately; the free keys can be regenerated in the provider console.
