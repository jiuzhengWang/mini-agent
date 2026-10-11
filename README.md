# mini-agent

A tiny coding agent built from scratch in Python — no agent framework, ~250 lines.
It chats, runs terminal commands, reads and writes files, and searches the web,
inside a ReAct-style loop: **ask → act → observe → repeat**.

## Quickstart

You need [uv](https://docs.astral.sh/uv/), a [DeepSeek](https://platform.deepseek.com/)
API key, and optionally a [serper.dev](https://serper.dev/) key for web search.

```bash
cp .env.example .env   # fill in your keys (or export them as env variables)
uv sync
uv run python main.py "list the files here and tell me what this project is"  # one-shot task
uv run python main.py                                                         # interactive REPL
uv run jupyter notebook tutorial.ipynb                                        # the tutorial
```

## How it works

Two files:

- **`main.py`** — the agent loop, the system prompt, the CLI.
- **`tools.py`** — tool schemas (what the model sees) next to the Python functions
  (what actually runs).

One loop iteration: send the conversation plus tool schemas to the model → the model
replies with tool calls → we execute them and append the outputs as `tool` messages →
repeat, until the model answers in plain text.

## Tools

| tool | what it does |
|---|---|
| `bash` | runs a shell command (dangerous ones ask for your confirmation first) |
| `read_file` / `write_file` | file access, jailed to the working directory |
| `web_search` | Google search via serper.dev |

Bad JSON, unknown tools, rejected commands: all become error *messages* the model can
read and recover from, not crashes.

## Build it yourself: one commit at a time

Every commit is a working milestone — `git checkout <hash>` and the project runs with
exactly the features it had at that point:

| # | commit | what works now | new concept |
|---|---|---|---|
| 1 | `89198ad` chore: init project with uv | `uv run python main.py` prints hello | git init, .gitignore, uv |
| 2 | `16b1de8` feat: load API config from .env | reports which API keys are set | secrets, .env, dotenv |
| 3 | `669427e` feat: ask DeepSeek a question | one-shot Q&A from the CLI | messages, role/content |
| 4 | `b02f4e7` feat: multi-turn chat with memory (REPL) | remembers earlier turns | stateless API, history list |
| 5 | `4c0b7a6` feat: agent loop with terminal tool | runs shell commands by itself | function calling, the ReAct loop |
| 6 | `d4ad212` feat: platform-aware system prompt | knows its OS/shell/cwd/date | system prompt, environment injection |
| 7 | `0c91e7a` feat: read and write file tools | writes and runs code | tool design, path jail |
| 8 | `00beca5` feat: search the web with Serper | answers fresh questions | third-party API as a tool |
| 9 | `57dc880` feat: safety guardrails for dangerous commands | asks before `rm -rf` | human-in-the-loop safety |
| 10 | `01dacee` feat: track token usage and cost | prints tokens per step | billing awareness |
| 11 | `aab4da8` docs: README and commit-by-commit curriculum | full docs | writeup |
| 12 | `02e9e00` docs: how to share and replay the commit history | bundle + patch dist | git bundle, format-patch |
| 13 | `aad902d` fix: smooth line editing in the REPL | prompt_toolkit, terminal quirks, wheel availability |
| 14 | this commit | tutorial.ipynb: one lesson per commit | notebook as courseware |

A step-by-step teaching guide (in Chinese) lives in [CURRICULUM.md](CURRICULUM.md).

## Safety and cost

- Dangerous commands (`rm -rf`, `sudo`, ...) need a human to type `y`; without an
  interactive terminal they are denied. The blocklist is intentionally simple — real
  isolation needs containers, not regexes.
- The file tools cannot leave the directory you launched the agent from.
- Every run prints its token usage and a rough cost estimate. Agent loops multiply
  tokens fast — watch them.

## Ideas to keep going

streaming output · compacting the context when the history grows long · loading
"skill" files · running the bash tool inside Docker · writing tests for tools.py
